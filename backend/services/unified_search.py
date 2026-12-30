"""Unified discovery pipeline shared by all three Discover sections.

Single source of truth for candidate retrieval, hard-exclusion filtering,
and hybrid ranking. Every Discover section (natural-language search,
personalized recommendations, catalog demo) funnels through this function
so results are consistent.

Design:
- Hard exclusions (content_to_avoid) remove candidates entirely.
- Positive preferences (gender, species, ability, genres, themes) are
  scoring signals only; unknown metadata is never treated as a confirmed
  match, but also does not eliminate a candidate.
- Generic words (family, death, power, fantasy, etc.) are suppressed in
  lexical and semantic scoring so they cannot inflate relevance.
- Ability-stealing / copying / absorbing / inheriting matches require
  verified evidence: either an ability-acquisition tag on the book, or
  explicit description language (steal/absorb/consume/kill-to-gain
  abilities/powers/skills). Generic magic, combat, death, or a male
  protagonist alone never counts as ability-acquisition evidence.
"""

from __future__ import annotations

import math
import re
from typing import Sequence

from sqlalchemy.orm import Session, selectinload

from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.schemas.book import BookResponse
from backend.services.pgvector_search import search_similar_books
from backend.services.query_preferences import (
    extract_query_exclusions,
    extract_query_positive_preferences,
    merge_content_to_avoid,
    normalize_exclusion_term,
)
from backend.services.recommendation_scoring import (
    _ABILITY_ACQUISITION_TAGS,
    _ALIAS_FAMILY,
    _AVOID_ALIASES,
    _PROTAGONIST_GENDER_PREFERENCES,
    _detail_value,
    _metadata_match_source,
    _metadata_names,
    _normalize,
    _phrase_present_non_negated,
    _POWER_TAG_PREFERENCES,
)
from backend.services.recommendation_service import (
    _explanation,
    dedupe_ranked_items,
    get_recommendation_context,
)
from backend.services.semantic_embedding import EmbeddingProvider, get_embedding_provider
from backend.services.theme_aliases import themes_match
from database.models.book import Book

logger = get_logger("novelnexus.backend.unified_search")

# Generic stopwords that must never dominate relevance on their own.
_GENERIC_STOPWORDS = {
    "family",
    "death",
    "power",
    "fantasy",
    "magic",
    "world",
    "life",
    "love",
    "time",
    "man",
    "woman",
    "boy",
    "girl",
    "king",
    "queen",
    "hero",
    "heroine",
    "protagonist",
    "lead",
    "character",
    "story",
    "novel",
    "book",
}

# Hard minimum: a candidate needs at least some evidence to be returned.
MIN_POSITIVE_SCORE = 1.0

# Semantic similarity floor for candidates to be considered relevant.
MIN_SEMANTIC_SIMILARITY = 0.60

# Hybrid weights. Semantic and lexical are retrieval signals; structured
# metadata matches are evidence signals. Weights sum to 1.0.
SEMANTIC_WEIGHT = 0.25
LEXICAL_WEIGHT = 0.20
STRUCTURED_WEIGHT = 0.55

# Score boost for verified mandatory-requirement matches (gender, species,
# ability acquisition). These are preferences, not hard constraints, so a
# book without verified evidence still appears but ranks lower.
VERIFIED_MATCH_BOOST = 20.0


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    ln = math.sqrt(sum(v * v for v in left))
    rn = math.sqrt(sum(v * v for v in right))
    if ln == 0 or rn == 0:
        return 0.0
    return dot / (ln * rn)


def _tokenize(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[\w]+", text.casefold(), flags=re.UNICODE)
        if len(token) >= 3 and token not in _GENERIC_STOPWORDS
    }


def _lexical_overlap(query: str, document: str) -> float:
    """Fraction of non-generic query tokens present in the document (0-100)."""
    qtokens = _tokenize(query)
    if not qtokens:
        return 0.0
    dtokens = _tokenize(document)
    matched = sum(1 for t in qtokens if t in dtokens)
    return (matched / len(qtokens)) * 100.0


def _build_document(book: Book) -> str:
    """Build search text from catalog fields only (never chapter text)."""
    parts: list[str] = []
    title = getattr(book, "title", None)
    if isinstance(title, str) and title.strip():
        parts.append(f"Title: {title.strip()}")
    author = getattr(book, "author", None)
    if isinstance(author, str) and author.strip():
        parts.append(f"Author: {author.strip()}")
    desc = getattr(book, "description", None)
    if isinstance(desc, str) and desc.strip():
        parts.append(f"Description: {desc.strip()}")
    for label, attr in (
        ("Genres", "genres"),
        ("Themes", "themes"),
        ("Tags", "tags"),
    ):
        values = _metadata_names(getattr(book, attr, []))
        if values:
            parts.append(f"{label}: {', '.join(values)}")
    details = getattr(book, "details", None)
    if details is not None:
        for field in (
            "protagonist_gender",
            "protagonist_characteristics",
            "power_system",
            "platform",
            "publication_status",
        ):
            value = _detail_value(book, field)
            if value:
                parts.append(f"{field}: {value}")
    for f in ("tone", "pacing", "length_category"):
        value = getattr(book, f, None)
        if isinstance(value, str) and value.strip():
            parts.append(f"{f}: {value.strip()}")
    return "\n".join(parts)


def _semantic_relevance(similarity: float) -> float | None:
    """Map cosine similarity to 0-100; None below floor."""
    if similarity < MIN_SEMANTIC_SIMILARITY:
        return None
    bounded = min(1.0, max(-1.0, similarity))
    return 100.0 * (bounded - MIN_SEMANTIC_SIMILARITY) / (1.0 - MIN_SEMANTIC_SIMILARITY)


def _avoided_present(book: Book, avoided_terms: list[str]) -> bool:
    """True if the book demonstrably matches any avoided term."""
    if not avoided_terms:
        return False
    text = _build_document(book)
    normalized_text = _normalize(text)
    for value in avoided_terms:
        term = normalize_exclusion_term(value)
        if not term:
            continue
        key = _normalize(term)
        phrases = set(_ALIAS_FAMILY.get(key, _AVOID_ALIASES.get(key, (key,))))
        for phrase in list(phrases):
            tokens = phrase.split()
            if tokens:
                if tokens[-1].endswith("s") and len(tokens[-1]) > 3:
                    phrases.add(" ".join([*tokens[:-1], tokens[-1][:-1]]))
                else:
                    phrases.add(" ".join([*tokens[:-1], tokens[-1] + "s"]))
        if any(_phrase_present_non_negated(normalized_text, phrase) for phrase in phrases):
            return True
    return False


def _extract_query_intent(query: str) -> dict:
    """Extract structured intent from a natural-language query.

    Returns:
      - exclusions: list[str]  -- hard-exclusion terms (content_to_avoid)
      - preferred_gender: str | None  -- "male" | "female" | None (preference)
      - preferred_species: str | None  -- "human" | None (preference)
      - preferred_ability: str | None  -- ability acquisition mechanism (preference)
      - preferred_genres: list[str]
      - preferred_themes: list[str]
    """
    normalized = _normalize(query)

    # Gender preference
    preferred_gender = None
    for phrase, gender in _PROTAGONIST_GENDER_PREFERENCES.items():
        if f" {phrase} " in f" {normalized} ":
            preferred_gender = gender
            break

    # Species preference
    preferred_species = None
    if re.search(r"\bhuman (?:protagonist|lead|main character|mc)\b", normalized):
        preferred_species = "human"

    # Ability acquisition preference
    preferred_ability = None
    for phrase, mechanism in _ABILITY_ACQUISITION_TAGS.items():
        if f" {phrase} " in f" {normalized} ":
            preferred_ability = mechanism
            break

    # Soft preferences from the lexicon
    soft_prefs = extract_query_positive_preferences(query)
    preferred_genres = soft_prefs.get("preferred_genres") or []
    preferred_themes = (
        (soft_prefs.get("reading_preferences") or {}).get("preferred_themes") or []
    )

    return {
        "exclusions": extract_query_exclusions(query),
        "preferred_gender": preferred_gender,
        "preferred_species": preferred_species,
        "preferred_ability": preferred_ability,
        "preferred_genres": preferred_genres,
        "preferred_themes": preferred_themes,
    }


def _gender_evidence(book: Book) -> tuple[bool, str | None]:
    """Check if book has verified protagonist gender metadata."""
    details = getattr(book, "details", None)
    if details is None:
        return False, None
    gender = _detail_value(book, "protagonist_gender")
    if gender:
        return True, gender
    # Also check tags
    tag_names = {_normalize(n) for n in _metadata_names(getattr(book, "tags", []))}
    for tag in tag_names:
        if tag.startswith("protagonist "):
            g = tag.split(" ", 1)[1]
            return True, g
    return False, None


def _species_evidence(book: Book) -> tuple[bool, str | None]:
    """Check if book has verified protagonist species metadata."""
    details = getattr(book, "details", None)
    if details is None:
        return False, None
    chars = _detail_value(book, "protagonist_characteristics")
    if chars:
        return True, chars
    return False, None


def _ability_evidence(book: Book) -> tuple[bool, str | None]:
    """Check if book has verified ability-acquisition tag evidence."""
    tag_names = {_normalize(n) for n in _metadata_names(getattr(book, "tags", []))}
    for mechanism, tag in _ABILITY_ACQUISITION_TAGS.items():
        if tag in tag_names:
            return True, mechanism
    return False, None


def _ability_description_evidence(book: Book) -> tuple[bool, str | None]:
    """Check book description for explicit ability-acquisition language.

    Only counts explicit steal/absorb/consume/kill-to-gain language
    about abilities/powers/skills. Generic magic, combat, or death
    references do not qualify.
    """
    desc = getattr(book, "description", None)
    if not isinstance(desc, str) or not desc.strip():
        return False, None
    text = desc.casefold()

    # Explicit ability acquisition mechanisms
    patterns = [
        # Steal/take abilities from others
        (r"steal[s]?\s+(?:the\s+)?(?:abilities|powers|skills)\s+(?:from|of)", "ability theft"),
        (r"steal[s]?\s+(?:abilities|powers|skills)", "ability theft"),
        (r"absorb[s]?\s+(?:the\s+)?(?:abilities|powers|skills)", "ability absorption"),
        (r"absorb[s]?\s+(?:abilities|powers|skills)", "ability absorption"),
        (r"consume[s]?\s+(?:the\s+)?(?:abilities|powers|skills)", "ability absorption"),
        (r"copy[ies]?\s+(?:the\s+)?(?:abilities|powers|skills)", "ability copying"),
        (r"copy[ies]?\s+(?:abilities|powers|skills)", "ability copying"),
        (r"inherit[s]?\s+(?:the\s+)?(?:abilities|powers|skills)", "ability inheritance"),
        (r"inherit[s]?\s+(?:abilities|powers|skills)", "ability inheritance"),
        # Kill/defeat to gain abilities
        (r"kill[s]?\s+(?:to\s+)?(?:gain|acquire|obtain|get|steal|absorb|copy|inherit)", "ability theft by killing"),
        (r"defeat[s]?\s+(?:to\s+)?(?:gain|acquire|obtain|get|steal|absorb|copy|inherit)", "ability theft by killing"),
        (r"murder[s]?\s+(?:to\s+)?(?:gain|acquire|obtain|get|steal|absorb|copy|inherit)", "ability theft by killing"),
    ]

    for pattern, mechanism in patterns:
        if re.search(pattern, text):
            return True, mechanism
    return False, None


def _structured_evidence(
    book: Book,
    preferred_genres: list[str],
    preferred_themes: list[str],
    preferred_gender: str | None,
    preferred_species: str | None,
    preferred_ability: str | None,
) -> tuple[float, list[str], list[str]]:
    """Compute structured-metadata score (0-100) and evidence lists.

    Only verified catalog metadata counts. Unknown values are never treated
    as confirmed matches. Returns (score, matching_preferences, evidence).
    """
    evidence: list[str] = []
    matching_prefs: list[str] = []
    total_items = 0
    matched_items = 0

    # Genre matches (verified metadata only)
    genre_names = {_normalize(n) for n in _metadata_names(getattr(book, "genres", []))}
    for genre in preferred_genres:
        total_items += 1
        if _normalize(genre) in genre_names:
            matched_items += 1
            matching_prefs.append(f"preferred genre: {genre}")
            evidence.append(f"genre {genre} matched book genre metadata")

    # Theme matches (verified metadata only, including book_details evidence)
    theme_names = _metadata_names(getattr(book, "themes", []))
    for theme in preferred_themes:
        total_items += 1
        source = None
        if themes_match(theme, theme_names):
            source = "book theme metadata"
        else:
            source = _metadata_match_source(theme, book)
        if source:
            matched_items += 1
            matching_prefs.append(f"preferred theme: {theme}")
            evidence.append(f"theme {theme} matched {source}")

    # Gender preference match (verified metadata only)
    if preferred_gender:
        total_items += 1
        has_evidence, actual_gender = _gender_evidence(book)
        if has_evidence and actual_gender and actual_gender.casefold() == preferred_gender.casefold():
            matched_items += 1
            matching_prefs.append(f"protagonist gender: {preferred_gender}")
            evidence.append(f"protagonist gender {actual_gender} verified in book_details")

    # Species preference match (verified metadata only)
    if preferred_species:
        total_items += 1
        has_evidence, actual_species = _species_evidence(book)
        if has_evidence and actual_species and preferred_species.casefold() in actual_species.casefold():
            matched_items += 1
            matching_prefs.append(f"protagonist species: {preferred_species}")
            evidence.append(f"protagonist species verified: {actual_species[:80]}")

    # Ability acquisition preference match (verified tag OR description evidence)
    if preferred_ability:
        total_items += 1
        has_evidence, actual_mechanism = _ability_evidence(book)
        if not has_evidence:
            has_evidence, actual_mechanism = _ability_description_evidence(book)
        if has_evidence and actual_mechanism == preferred_ability:
            matched_items += 1
            matching_prefs.append(f"ability acquisition: {preferred_ability}")
            evidence.append(f"ability-acquisition evidence verified: {preferred_ability}")

    score = (matched_items / total_items * 100.0) if total_items > 0 else 0.0
    return score, matching_prefs, evidence


def search_and_rank(
    db: Session,
    query: str,
    limit: int = 10,
    *,
    user_id: int | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    genre_filter: str | None = None,
    theme_filter: str | None = None,
    tone_filter: str | None = None,
    pacing_filter: str | None = None,
    length_filter: str | None = None,
) -> dict:
    """Unified discovery pipeline.

    1. Parse query into exclusions (hard filter) + preferences (scoring).
    2. Load candidates (excluding user's library for authenticated users).
    3. Apply hard exclusions (candidates removed entirely).
    4. Apply structured filters (genre/theme/tone/pacing/length).
    5. Rank survivors with hybrid scoring (semantic + lexical + structured).
    6. Return results with grounded explanations.
    """
    query = (query or "").strip()

    # --- Step 1: Parse query ---
    intent = _extract_query_intent(query)
    exclusions = intent["exclusions"]
    preferred_gender = intent["preferred_gender"]
    preferred_species = intent["preferred_species"]
    preferred_ability = intent["preferred_ability"]
    query_genres = intent["preferred_genres"]
    query_themes = intent["preferred_themes"]

    # Load user context (saved preferences + library exclusion)
    if user_id is not None:
        saved_genres, saved_prefs, candidate_books = get_recommendation_context(db, user_id)
    else:
        saved_genres = []
        saved_prefs = {}
        candidate_books = (
            db.query(Book)
            .options(
                selectinload(Book.genres),
                selectinload(Book.themes),
                selectinload(Book.tags),
                selectinload(Book.details),
            )
            .order_by(Book.id.desc())
            .all()
        )

    # Merge query soft preferences over saved profile
    seen_genres = {str(g).casefold() for g in saved_genres}
    preferred_genres = [
        *saved_genres,
        *[g for g in query_genres if isinstance(g, str) and g.casefold() not in seen_genres],
    ]

    saved_themes = (saved_prefs.get("preferred_themes") or []) if saved_prefs else []
    seen_themes = {str(t).casefold() for t in saved_themes}
    preferred_themes = [
        *saved_themes,
        *[t for t in query_themes if isinstance(t, str) and t.casefold() not in seen_themes],
    ]

    # Apply CLI overrides
    if genre_filter:
        preferred_genres = [g for g in preferred_genres if _normalize(g) != _normalize(genre_filter)] + [genre_filter]
    if theme_filter:
        preferred_themes = [t for t in preferred_themes if _normalize(t) != _normalize(theme_filter)] + [theme_filter]

    content_to_avoid = merge_content_to_avoid(
        saved_prefs.get("content_to_avoid") if saved_prefs else [],
        exclusions,
    )

    # --- Step 2: Apply hard exclusions (filter OUT) ---
    # Only content_to_avoid is a hard constraint. Gender/species/ability are
    # scoring preferences, not eliminators.
    survivors: list[Book] = []
    for book in candidate_books:
        if _avoided_present(book, content_to_avoid):
            continue
        # Hard exclusion: when query requires male protagonist, exclude
        # confirmed female-led and ensemble-protagonist books.
        if preferred_gender and preferred_gender.casefold() == "male":
            has_g, actual_g = _gender_evidence(book)
            if has_g and actual_g and actual_g.casefold() in ("female", "ensemble"):
                continue
        # Structured filters (hard constraints from UI filters)
        if genre_filter:
            genre_names = {_normalize(n) for n in _metadata_names(getattr(book, "genres", []))}
            if _normalize(genre_filter) not in genre_names:
                continue
        if theme_filter:
            theme_names = _metadata_names(getattr(book, "themes", []))
            if not themes_match(theme_filter, theme_names):
                continue
        if tone_filter:
            tone_val = getattr(book, "tone", None)
            if not isinstance(tone_val, str) or _normalize(tone_val) != _normalize(tone_filter):
                continue
        if pacing_filter:
            pacing_val = getattr(book, "pacing", None)
            if not isinstance(pacing_val, str) or _normalize(pacing_val) != _normalize(pacing_filter):
                continue
        if length_filter:
            length_val = getattr(book, "length_category", None)
            if not isinstance(length_val, str) or _normalize(length_val) != _normalize(length_filter):
                continue
        survivors.append(book)

    if not survivors:
        return {
            "recommendations": [],
            "mode": "semantic" if settings.semantic_recommendations_enabled else "deterministic_fallback",
            "message": (
                "No catalog books match your requirements after applying "
                "exclusions and filters."
            ),
        }

    # --- Step 3: Hybrid ranking ---
    query_text = f"query: {query}" if query else ""

    # Semantic similarities via pgvector (pre-computed embeddings)
    similarity_by_id: dict[int, float] = {}
    provider = embedding_provider or get_embedding_provider()
    try:
        if query_text:
            query_vec = provider.embed([query_text])[0]
            similarity_by_id = search_similar_books(query_vec, limit=len(survivors))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Semantic retrieval unavailable error_type=%s", type(exc).__name__)

    # Compute scores
    ranked: list[dict] = []
    for book in survivors:
        book_id = book.id
        doc = _build_document(book)

        # Semantic component
        sim = similarity_by_id.get(book_id, 0.0)
        sem_score = _semantic_relevance(sim) if sim >= MIN_SEMANTIC_SIMILARITY else None

        # Lexical component
        lex_score = _lexical_overlap(query, doc) if query else 0.0

        # Structured component (verified metadata only)
        struct_score, matching_prefs, struct_evidence = _structured_evidence(
            book,
            preferred_genres,
            preferred_themes,
            preferred_gender,
            preferred_species,
            preferred_ability,
        )

        # Hybrid blend
        components = []
        if sem_score is not None:
            components.append(SEMANTIC_WEIGHT * sem_score)
        if lex_score > 0:
            components.append(LEXICAL_WEIGHT * lex_score)
        if struct_score > 0:
            components.append(STRUCTURED_WEIGHT * struct_score)

        if not components:
            continue  # no evidence at all

        final_score = min(100.0, sum(components))

        if final_score < MIN_POSITIVE_SCORE:
            continue

        # Build explanation from actual evidence
        evidence_parts = list(struct_evidence)
        if sem_score is not None:
            evidence_parts.append(
                f"semantic similarity {sim:.2f} against query (title, description, metadata)"
            )
        if lex_score > 0:
            evidence_parts.append(f"lexical overlap {lex_score:.0f}% with query terms")

        explanation = _explanation(tuple(matching_prefs), tuple(evidence_parts), ())

        ranked.append({
            "book": BookResponse.model_validate(book),
            "score": round(final_score, 2),
            "explanation": explanation,
            "matching_preferences": matching_prefs,
            "matching_genres": [
                g for g in preferred_genres
                if _normalize(g) in {_normalize(n) for n in _metadata_names(getattr(book, "genres", []))}
            ],
            "matching_evidence": evidence_parts,
        })

    ranked.sort(key=lambda r: r["score"], reverse=True)
    ranked = dedupe_ranked_items(ranked)
    return {
        "recommendations": ranked[:limit],
        "mode": "semantic" if settings.semantic_recommendations_enabled and similarity_by_id else "deterministic_fallback",
        "message": None,
    }


def search_recommendations_unified(
    db: Session,
    user_id: int,
    query: str,
    limit: int = 10,
    *,
    embedding_provider: EmbeddingProvider | None = None,
    genre_filter: str | None = None,
    theme_filter: str | None = None,
    tone_filter: str | None = None,
    pacing_filter: str | None = None,
    length_filter: str | None = None,
) -> dict:
    """Convenience wrapper matching the existing search_recommendations signature."""
    return search_and_rank(
        db=db,
        query=query,
        limit=limit,
        user_id=user_id,
        embedding_provider=embedding_provider,
        genre_filter=genre_filter,
        theme_filter=theme_filter,
        tone_filter=tone_filter,
        pacing_filter=pacing_filter,
        length_filter=length_filter,
    )


def get_recommendations_unified(
    db: Session,
    user_id: int,
    limit: int = 10,
    *,
    extra_content_to_avoid: list[str] | None = None,
    query_soft_preferences: dict | None = None,
) -> list[dict]:
    """Convenience wrapper for the personalized-recommendations endpoint.

    Uses an empty query so ranking is driven by saved profile preferences.
    Hard exclusions still apply.
    """
    result = search_and_rank(
        db=db,
        query="",
        limit=limit,
        user_id=user_id,
    )
    recs = result.get("recommendations", [])
    # Apply extra_content_to_avoid as hard filter (defense in depth)
    if extra_content_to_avoid:
        filtered = []
        for rec in recs:
            book = rec["book"]
            if not _avoided_present(book, extra_content_to_avoid):
                filtered.append(rec)
        recs = filtered
    return recs[:limit]
