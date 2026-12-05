"""Semantic and hybrid ranking for one-shot catalog search."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.schemas.book import BookResponse
from backend.services.recommendation_scoring import AVOID_PENALTY_POINTS, score_book
from backend.services.recommendation_service import (
    _explanation,
    get_recommendation_context,
    get_recommendations,
)
from backend.services.semantic_embedding import EmbeddingProvider, get_embedding_provider


logger = get_logger("novelnexus.backend.semantic_recommendations")
SEMANTIC_WEIGHT = 0.70
DETERMINISTIC_WEIGHT = 0.30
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

    for label, attribute in (
        ("Tone", "tone"),
        ("Pacing", "pacing"),
        ("Length", "length_category"),
    ):
        value = getattr(book, attribute, None)
        if isinstance(value, str) and value.strip():
            fields.append(f"{label}: {value.strip()}")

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


def rank_books(
    query: str,
    books: Sequence[object],
    preferred_genres: Sequence[str],
    reading_preferences: dict,
    embedding_provider: EmbeddingProvider | None,
    limit: int,
    *,
    similarity_by_book_id: Mapping[int, float] | None = None,
) -> list[dict]:
    """Rank candidates by fixed-scale cosine relevance and profile score.

    Hybrid score = 70% fixed semantic relevance + 30% deterministic positive
    profile score - the existing full 0–30 point avoid penalty. Candidates
    below ``MIN_SEMANTIC_SIMILARITY`` are omitted before blending.
    """
    documents = [(book, build_book_document(book)) for book in books]
    documents = [(book, document) for book, document in documents if document.strip()]
    if not documents:
        return []

    if similarity_by_book_id is None:
        if embedding_provider is None:
            raise ValueError("An embedding provider is required for semantic ranking")
        vectors = embedding_provider.embed(
            [
                f"query: {query}",
                *(f"passage: {document}" for _, document in documents),
            ]
        )
        if len(vectors) != len(documents) + 1:
            raise ValueError("Embedding provider returned an unexpected vector count")

        query_vector = vectors[0]
        scored = [
            (book, _cosine(query_vector, vector))
            for (book, _document), vector in zip(documents, vectors[1:])
        ]
    else:
        # Persistent vector stores provide the cosine similarities. Reuse the
        # same scoring/penalty code without embedding the documents twice.
        scored = [
            (book, similarity_by_book_id[book.id])
            for book, _document in documents
            if book.id in similarity_by_book_id
        ]

    ranked: list[dict] = []
    avoided_preferences = reading_preferences.get("content_to_avoid", [])
    avoided_count = len(avoided_preferences) if isinstance(avoided_preferences, list) else 0
    for book, similarity in scored:
        semantic_relevance = cosine_to_semantic_relevance(similarity)
        if semantic_relevance is None:
            continue
        deterministic = score_book(book, preferred_genres, reading_preferences)
        avoid_penalty = (
            AVOID_PENALTY_POINTS * len(deterministic.avoided_matches) / avoided_count
            if avoided_count
            else 0.0
        )
        deterministic_before_penalty = deterministic.positive_score
        hybrid_score = max(
            0.0,
            min(
                100.0,
                SEMANTIC_WEIGHT * semantic_relevance
                + DETERMINISTIC_WEIGHT * deterministic_before_penalty
                - avoid_penalty,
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

    ranked.sort(key=lambda item: (item["score"], item["book"].id), reverse=True)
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
    agentic_failure_message = None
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
        return {
            "recommendations": get_recommendations(db, user_id, limit),
            "mode": "deterministic_fallback",
            "message": agentic_failure_message
            or "Semantic search is disabled; these results use your saved preferences.",
        }

    try:
        preferred_genres, reading_preferences, books = get_recommendation_context(
            db, user_id
        )
        provider = embedding_provider or get_embedding_provider()
        results = rank_books(
            query,
            books,
            preferred_genres,
            reading_preferences,
            provider,
            limit,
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
        return {
            "recommendations": get_recommendations(db, user_id, limit),
            "mode": "deterministic_fallback",
            "message": "Semantic search is unavailable; these results use your saved preferences.",
        }
