"""Semantic and hybrid ranking for one-shot catalog search."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from collections.abc import Mapping, Sequence
from threading import Lock
from weakref import WeakKeyDictionary

from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.schemas.book import BookResponse
from backend.services.query_preferences import (
    extract_query_exclusions,
    extract_query_positive_preferences,
    merge_content_to_avoid,
)
from backend.services.recommendation_scoring import score_book
from backend.services.recommendation_service import (
    _explanation,
    get_recommendation_context,
    get_recommendations,
    rank_sort_key,
)
from backend.services.semantic_embedding import EmbeddingProvider, get_embedding_provider
from backend.services.work_dedupe import dedupe_ranked_items


logger = get_logger("novelnexus.backend.semantic_recommendations")
SEMANTIC_WEIGHT = 0.70
DETERMINISTIC_WEIGHT = 0.30
LEXICAL_WEIGHT = 0.15
# Provisional MVP floor. It is a cosine-similarity cutoff, not a quality claim;
# tune it later against a larger, labeled catalog.
MIN_SEMANTIC_SIMILARITY = 0.65


def cosine_to_semantic_relevance(similarity: float) -> float | None:
    """Map cosine similarity to a fixed 0–100 score; return None below the floor.

    Similarity 0.65 maps to 0, 1.0 maps to 100, and values between them are
    linearly scaled. Cosine similarity is not a probability, and this mapping
    does not depend on the other books in a user's candidate set.
    """
    if similarity < MIN_SEMANTIC_SIMILARITY:
        return None
    bounded_similarity = min(1.0, max(-1.0, similarity))
    return 100.0 * (
        (bounded_similarity - MIN_SEMANTIC_SIMILARITY)
        / (1.0 - MIN_SEMANTIC_SIMILARITY)
    )


def build_book_document(book: object) -> str:
    """Build search text only from catalog fields; chapter text is never used."""
    fields: list[str] = []
    for label, value in (
        ("Title", getattr(book, "title", None)),
        ("Author", getattr(book, "author", None)),
        ("Description", getattr(book, "description", None)),
    ):
        if isinstance(value, str) and value.strip():
            fields.append(f"{label}: {value.strip()}")

    for label in ("Genres", "Themes", "Tags"):
        values = getattr(book, label.casefold(), None) or []
        names = [
            value.strip()
            for item in values
            if isinstance((value := item if isinstance(item, str) else getattr(item, "name", None)), str)
            and value.strip()
        ]
        if names:
            fields.append(f"{label}: {', '.join(names)}")

    # Verified catalog metadata (Phase L2.5): typed descriptor fields only,
    # deterministic order, "unknown"/missing values omitted (never indexed
    # as content). Provenance/audit fields are intentionally excluded.
    details = getattr(book, "details", None)
    if details is not None:
        def _known(field: str) -> str | None:
            value = details.get(field) if isinstance(details, dict) else getattr(details, field, None)
            if isinstance(value, str) and value.strip() and value.strip().casefold() != "unknown":
                return value.strip()
            return None

        for label, field in (
            ("Protagonist", "protagonist_gender"),
            ("Power system", "power_system"),
            ("Platform", "platform"),
            ("Publication status", "publication_status"),
        ):
            value = _known(field)
            if value:
                fields.append(f"{label}: {value}")

    for label, attribute in (
        ("Tone", "tone"),
        ("Pacing", "pacing"),
        ("Length", "length_category"),
    ):
        value = getattr(book, attribute, None)
        if isinstance(value, str) and value.strip():
            fields.append(f"{label}: {value.strip()}")

    # Ability acquisition tags as readable phrases so lexical matching can
    # distinguish "steal by killing" from "copy abilities" or "absorb powers".
    acquisition_tag_phrases = {
        "ability-theft": "ability theft",
        "ability-theft-by-killing": "ability theft by killing",
        "ability-copying": "ability copying",
        "ability-absorption": "ability absorption",
        "ability-inheritance": "ability inheritance",
    }
    tag_names = [
        item if isinstance(item, str) else getattr(item, "name", None)
        for item in (getattr(book, "tags", None) or [])
        if isinstance((item if isinstance(item, str) else getattr(item, "name", None)), str)
    ]
    for raw_name in tag_names:
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        key = _normalize_document_text(raw_name)
        phrase = acquisition_tag_phrases.get(key)
        if phrase and phrase not in fields:
            fields.append(f"Ability acquisition: {phrase}")

    return "\n".join(fields)


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("Embedding vectors have incompatible dimensions")
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


_PASSAGE_EMBEDDING_CACHE: WeakKeyDictionary = WeakKeyDictionary()
_CACHE_LOCK = Lock()


def _passage_embedding_cache(provider: object) -> dict[str, list[float]]:
    """Return a per-provider, document-hash-keyed passage embedding cache.

    Embeddings are deterministic for a fixed model and document, so caching
    them avoids re-embedding the whole catalog on every query. The cache is
    keyed by provider instance and reclaimed when that instance is collected;
    a provider that cannot be weakly referenced simply gets a fresh (correct,
    less reusable) cache.
    """
    try:
        entry = _PASSAGE_EMBEDDING_CACHE.get(provider)
    except TypeError:
        return {}
    model = getattr(provider, "model_name", None)
    if entry is None or entry[0] != model:
        entry = (model, {})
        _PASSAGE_EMBEDDING_CACHE[provider] = entry
    return entry[1]


def _document_hash(document: str) -> str:
    return hashlib.sha1(document.encode("utf-8")).hexdigest()


def _normalize_document_text(value: str) -> str:
    """Normalize a tag name for acquisition-phrase lookup."""
    return " ".join(re.findall(r"[\w]+", value.casefold(), flags=re.UNICODE))


def _tokenize(text: str) -> set[str]:
    """Normalized tokens (length >= 3) for lexical overlap scoring."""
    return {
        token
        for token in re.findall(r"[\w]+", text.casefold(), flags=re.UNICODE)
        if len(token) >= 3
    }


def _lexical_score(query: str, document: str) -> float:
    """Term-containment lexical score (0-100): fraction of query tokens in doc.

    Deterministic and dependency-free; used as the lexical half of hybrid
    ranking when ``lexical_weight`` is greater than zero. Ability-acquisition
    verbs (steal, kill, absorb, drain, inherit) surface via document text
    without any per-search LLM call.
    """
    query_tokens = _tokenize(query)
    if not query_tokens:
        return 0.0
    doc_tokens = _tokenize(document)
    matched = sum(1 for token in query_tokens if token in doc_tokens)
    return (matched / len(query_tokens)) * 100.0


def rank_books(
    query: str,
    books: Sequence[object],
    preferred_genres: Sequence[str],
    reading_preferences: dict,
    embedding_provider: EmbeddingProvider | None,
    limit: int,
    *,
    similarity_by_book_id: Mapping[int, float] | None = None,
    lexical_weight: float = 0.0,
) -> list[dict]:
    """Rank candidates by fixed-scale cosine relevance and profile score.

    Hybrid score = 70% fixed semantic relevance + 30% deterministic positive
    profile score. When ``lexical_weight`` is greater than zero, semantic and
    deterministic weights are scaled by ``(1 - lexical_weight)`` and a
    dependency-free lexical term-containment score is blended in; with the
    default ``lexical_weight=0.0`` results are identical to the pure semantic
    blend. Candidates matching ``content_to_avoid`` are hard-rejected before
    blending. Candidates below ``MIN_SEMANTIC_SIMILARITY`` are omitted before
    blending.
    """
    if not 0.0 <= lexical_weight <= 1.0:
        raise ValueError("lexical_weight must be between 0.0 and 1.0")
    semantic_weight = SEMANTIC_WEIGHT * (1.0 - lexical_weight)
    deterministic_weight = DETERMINISTIC_WEIGHT * (1.0 - lexical_weight)
    documents = [(book, build_book_document(book)) for book in books]
    documents = [(book, document) for book, document in documents if document.strip()]
    if not documents:
        return []

    if similarity_by_book_id is None:
        if embedding_provider is None:
            raise ValueError("An embedding provider is required for semantic ranking")
        shared = _passage_embedding_cache(embedding_provider)
        with _CACHE_LOCK:
            cached = dict(shared)
        missing = [
            index
            for index, (_book, document) in enumerate(documents)
            if _document_hash(document) not in cached
        ]
        query_text = f"query: {query}"
        if missing:
            # Embed only the query plus documents not already cached, so a
            # warm catalog costs one short query embedding per search instead
            # of re-embedding every book.
            batch = [query_text] + [
                f"passage: {documents[index][1]}" for index in missing
            ]
            batch_vectors = embedding_provider.embed(batch)
            if len(batch_vectors) != len(batch):
                raise ValueError(
                    "Embedding provider returned an unexpected vector count"
                )
            query_vector = batch_vectors[0]
            for offset, index in enumerate(missing, start=1):
                cached[_document_hash(documents[index][1])] = batch_vectors[offset]
        else:
            query_vectors = embedding_provider.embed([query_text])
            if len(query_vectors) != 1:
                raise ValueError(
                    "Embedding provider returned an unexpected vector count"
                )
            query_vector = query_vectors[0]
        with _CACHE_LOCK:
            shared.update(cached)

        vectors = [cached[_document_hash(document)] for _book, document in documents]
        scored = [
            (book, _cosine(query_vector, vector), document)
            for (book, document), vector in zip(documents, vectors)
        ]
    else:
        # Persistent vector stores provide the cosine similarities. Reuse the
        # same scoring/penalty code without embedding the documents twice.
        scored = [
            (book, similarity_by_book_id[book.id], document)
            for book, document in documents
            if book.id in similarity_by_book_id
        ]

    ranked: list[dict] = []
    for book, similarity, document in scored:
        semantic_relevance = cosine_to_semantic_relevance(similarity)
        if semantic_relevance is None:
            continue
        deterministic = score_book(book, preferred_genres, reading_preferences)
        # Hard constraint: any avoided-content match rejects the candidate
        # entirely, regardless of semantic relevance.
        if deterministic.score == 0.0 and deterministic.avoided_matches:
            continue
        hybrid_score = max(
            0.0,
            min(
                100.0,
                semantic_weight * semantic_relevance
                + deterministic_weight * deterministic.positive_score
                + lexical_weight * _lexical_score(query, document),
            ),
        )
        if hybrid_score <= 0:
            continue
        matching_evidence = [
            "cosine similarity uses title, author, description, and available structured metadata"
        ]
        matching_evidence.extend(deterministic.matching_evidence)
        ranked.append(
            {
                "book": BookResponse.model_validate(book),
                "score": round(hybrid_score, 2),
                "explanation": _explanation(
                    deterministic.matching_preferences,
                    tuple(matching_evidence),
                    deterministic.avoided_matches,
                ),
                "matching_preferences": list(deterministic.matching_preferences),
                "matching_genres": list(deterministic.matching_genres),
                "matching_evidence": matching_evidence,
            }
        )

    ranked.sort(key=rank_sort_key, reverse=True)
    # Work-level dedupe before top-N: alternate editions of one work must not
    # occupy multiple slots.
    ranked = dedupe_ranked_items(ranked)
    return ranked[:limit]


def search_recommendations(
    db: Session,
    user_id: int,
    query: str,
    limit: int = 10,
    *,
    embedding_provider: EmbeddingProvider | None = None,
) -> dict:
    """Search semantically when enabled; degrade to profile ranking safely."""
    # B2/B3: current-query hard exclusions are extracted once, here, and
    # applied on every path below (semantic, deterministic, and the
    # agentic-failure fallback) so no mode silently drops them.
    query_exclusions = extract_query_exclusions(query)
    # Query-aware deterministic fallback: soft preferences stated in the
    # current query are used even when the saved profile is empty.
    query_soft_preferences = extract_query_positive_preferences(query)
    agentic_failure_message = None
    # Phase L1 live research (deterministic orchestrator). OFF unless
    # explicitly enabled; when it returns no recommendations the legacy
    # chain below runs unchanged. CrewAI remains available behind its own
    # flag until benchmark parity is demonstrated (decision D1).
    if settings.live_research_enabled:
        try:
            from backend.services.research_orchestrator import run_live_research

            live_result = run_live_research(
                db,
                user_id,
                query,
                limit,
                query_soft_preferences=query_soft_preferences,
            )
            if live_result.get("recommendations"):
                return live_result
        except Exception as exc:
            logger.info(
                "Live research unavailable; falling back error_type=%s",
                type(exc).__name__,
            )
    if settings.agentic_discovery_enabled:
        try:
            from backend.services.agentic_discovery_service import search_with_agents

            return search_with_agents(db, user_id, query, limit)
        except Exception as exc:
            # The agent service logs only the error type; never include query or
            # locally generated model text in application logs.
            logger.exception(
                "Agentic discovery failed; falling back error_type=%s",
                type(exc).__name__,
            )
            agentic_failure_message = (
                "Local AI discovery is unavailable; showing existing recommendations instead."
            )

    if not settings.semantic_recommendations_enabled:
        recommendations = get_recommendations(
            db,
            user_id,
            limit,
            extra_content_to_avoid=query_exclusions,
            query_soft_preferences=query_soft_preferences,
        )
        message = agentic_failure_message or (
            "Semantic search is disabled; these results use your saved preferences."
        )
        if not recommendations:
            message = (
                f"{message} No eligible recommendations match your query "
                "and saved preferences."
            )
        return {
            "recommendations": recommendations,
            "mode": "deterministic_fallback",
            "message": message,
        }

    try:
        preferred_genres, reading_preferences, books = get_recommendation_context(
            db, user_id
        )
        # L2.5: apply the same query-aware soft preferences the deterministic
        # fallback uses, so "epic fantasy" boosts epic-fantasy candidates and
        # appears in grounded explanations instead of being ignored here.
        query_genres = query_soft_preferences.get("preferred_genres") or []
        query_themes = (
            query_soft_preferences.get("reading_preferences") or {}
        ).get("preferred_themes") or []
        if query_genres:
            preferred_genres = list(
                dict.fromkeys([*preferred_genres, *query_genres])
            )
        if query_themes:
            reading_preferences = {
                **reading_preferences,
                "preferred_themes": list(
                    dict.fromkeys(
                        [
                            *(reading_preferences.get("preferred_themes") or []),
                            *query_themes,
                        ]
                    )
                ),
            }
        reading_preferences = {
            **reading_preferences,
            "content_to_avoid": merge_content_to_avoid(
                reading_preferences.get("content_to_avoid"), query_exclusions
            ),
        }
        provider = embedding_provider or get_embedding_provider()
        # Try pgvector for book similarities (pre-computed embeddings)
        similarity_by_book_id = None
        try:
            from backend.services.pgvector_search import search_similar_books
            query_vec = provider.embed([f"query: {query}"])[0]
            similarity_by_book_id = search_similar_books(query_vec, limit=100)
        except Exception:
            similarity_by_book_id = None
        results = rank_books(
            query,
            books,
            preferred_genres,
            reading_preferences,
            provider,
            limit,
            similarity_by_book_id=similarity_by_book_id,
            lexical_weight=LEXICAL_WEIGHT,
        )
        return {
            "recommendations": results,
            "mode": "semantic",
            "message": agentic_failure_message,
        }
    except Exception as exc:
        # Avoid logging the exception message or request text; a model/tokenizer
        # error can include user-provided text. The type is useful diagnostic data.
        logger.error("Semantic search failed; using deterministic fallback error_type=%s", type(exc).__name__)
        recommendations = get_recommendations(
            db,
            user_id,
            limit,
            extra_content_to_avoid=query_exclusions,
            query_soft_preferences=query_soft_preferences,
        )
        message = "Semantic search is unavailable; these results use your saved preferences."
        if not recommendations:
            message += (
                " No eligible recommendations match your query "
                "and saved preferences."
            )
        return {
            "recommendations": recommendations,
            "mode": "deterministic_fallback",
            "message": message,
        }


def _default_manifest_path() -> str:
    base = os.environ.get("NOVELNEXUS_CACHE_DIR") or tempfile.gettempdir()
    return os.path.join(base, "novelnexus", "embedding_manifest.json")


def reindex_embeddings(
    books: Sequence[object],
    embedding_provider: EmbeddingProvider | None = None,
    manifest_path: str | None = None,
) -> dict:
    """Idempotently (re)embed catalog books, persisting a content-hash manifest.

    Only books whose document hash changed (or are new) are embedded. The
    manifest maps document SHA-1 hashes to embedding vectors and is reused on
    subsequent calls, warming the in-memory passage cache so warm-catalog
    searches avoid re-embedding. Returns per-call stats.
    """
    if embedding_provider is None:
        embedding_provider = get_embedding_provider()
    path = manifest_path or _default_manifest_path()
    documents = [(book, build_book_document(book)) for book in books]
    documents = [(book, document) for book, document in documents if document.strip()]
    if not documents:
        return {"inserted": 0, "reused": 0, "total": 0, "manifest_path": path}

    manifest: dict[str, list[float]] = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            if isinstance(loaded, dict):
                manifest = {
                    key: value
                    for key, value in loaded.items()
                    if isinstance(key, str) and isinstance(value, list)
                }
        except (json.JSONDecodeError, OSError, ValueError):
            manifest = {}

    to_embed = [
        (book, document)
        for book, document in documents
        if _document_hash(document) not in manifest
    ]
    inserted = 0
    if to_embed:
        batch = [f"passage: {document}" for _book, document in to_embed]
        vectors = embedding_provider.embed(batch)
        if len(vectors) != len(to_embed):
            raise ValueError("Embedding provider returned an unexpected vector count")
        for (_book, document), vector in zip(to_embed, vectors):
            manifest[_document_hash(document)] = vector
            inserted += 1

    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle)
    except OSError:
        # Best-effort persistence; the in-memory cache is still warmed below.
        pass

    shared = _passage_embedding_cache(embedding_provider)
    with _CACHE_LOCK:
        cached = dict(shared)
        cached.update(manifest)
        shared.update(cached)

    reused = len(documents) - inserted
    return {"inserted": inserted, "reused": reused, "total": len(documents), "manifest_path": path}

