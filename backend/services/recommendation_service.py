"""Database orchestration for recommendations; ranking stays pure/testable."""

from sqlalchemy.orm import Session, selectinload

from backend.schemas.book import BookResponse
from backend.services.query_preferences import merge_content_to_avoid
from backend.services.recommendation_scoring import score_book
from backend.services.work_dedupe import dedupe_ranked_items
from database.models.book import Book
from database.models.library import UserLibraryEntry, UserPreferredGenre
from database.models.user_profile import UserProfile


def rank_sort_key(item: dict):
    """Deterministic ranking order (Phase L2.1): score first, then evidence
    breadth (more matched preferences, then more matched genres), then book
    id. Equal-score candidates with richer matched evidence outrank thinner
    ones instead of falling to id order alone. Book id remains the final
    deterministic tie-break; when score and evidence are identical there is
    no discriminating signal and no relevance is manufactured beyond that
    stable order."""
    return (
        item["score"],
        len(item.get("matching_preferences") or []),
        len(item.get("matching_genres") or []),
        item["book"].id,
    )


def _explanation(
    matches: tuple[str, ...],
    evidence: tuple[str, ...],
    avoided: tuple[str, ...],
) -> str:
    parts = []
    if matches:
        parts.append("Matches " + "; ".join(dict.fromkeys(matches)) + ".")
    if evidence:
        parts.append("Evidence: " + "; ".join(dict.fromkeys(evidence)) + ".")
    if avoided:
        # Defensive only: avoided candidates score 0 and are filtered out by
        # callers, so this text should never reach a returned explanation.
        parts.append(
            "Excluded for matching content you asked to avoid: "
            + ", ".join(avoided)
            + "."
        )
    return " ".join(parts)


def get_recommendation_context(db: Session, user_id: int):
    """Load the caller's preferences and catalog candidates outside their library."""
    profile = (
        db.query(UserProfile)
        .options(
            selectinload(UserProfile.genre_preferences).joinedload(
                UserPreferredGenre.genre
            )
        )
        .filter(UserProfile.user_id == user_id)
        .first()
    )
    if profile is None:
        # No profile row yet (e.g. password signup that never saved
        # preferences): the catalog is still eligible; only the saved
        # preferences are empty. Current-query preferences apply downstream.
        preferred_genres = []
        reading_preferences = {}
    else:
        preferred_genres = profile.preferred_genres
        reading_preferences = profile.reading_preferences or {}
    saved_book_ids = (
        db.query(UserLibraryEntry.book_id)
        .filter(UserLibraryEntry.user_id == user_id)
    )
    books = (
        db.query(Book)
        .options(
            selectinload(Book.genres),
            selectinload(Book.themes),
            selectinload(Book.tags),
        )
        .filter(~Book.id.in_(saved_book_ids))
        .order_by(Book.id.desc())
        .all()
    )
    return preferred_genres, reading_preferences, books


def get_recommendations(
    db: Session,
    user_id: int,
    limit: int = 10,
    *,
    extra_content_to_avoid: list[str] | None = None,
    query_soft_preferences: dict | None = None,
) -> list[dict]:
    preferred_genres, reading_preferences, books = get_recommendation_context(
        db, user_id
    )
    if query_soft_preferences:
        # Query-aware fallback: soft preferences stated in the current query
        # are merged over the saved profile so an empty profile does not make
        # deterministic ranking return nothing. Scoring still requires real
        # candidate evidence; nothing is invented for books.
        extra_genres = query_soft_preferences.get("preferred_genres") or []
        seen_genres = {str(g).casefold() for g in preferred_genres}
        preferred_genres = [
            *preferred_genres,
            *[
                g
                for g in extra_genres
                if isinstance(g, str) and g.casefold() not in seen_genres
            ],
        ]
        extra_prefs = query_soft_preferences.get("reading_preferences") or {}
        merged_prefs = dict(reading_preferences)
        for key, extra_values in extra_prefs.items():
            current = merged_prefs.get(key) or []
            seen_values = {str(v).casefold() for v in current if isinstance(v, str)}
            merged_prefs[key] = [
                *current,
                *[
                    v
                    for v in (extra_values or [])
                    if isinstance(v, str) and v.casefold() not in seen_values
                ],
            ]
        reading_preferences = merged_prefs
    if extra_content_to_avoid:
        # Current-query exclusions apply on top of saved-profile preferences
        # (deterministic and agentic/semantic-failure fallback paths).
        reading_preferences = {
            **reading_preferences,
            "content_to_avoid": merge_content_to_avoid(
                reading_preferences.get("content_to_avoid"),
                extra_content_to_avoid,
            ),
        }

    ranked = []
    for book in books:
        result = score_book(book, preferred_genres, reading_preferences)
        if result.score <= 0:
            continue
        ranked.append(
            {
                "book": BookResponse.model_validate(book),
                "score": result.score,
                "explanation": _explanation(
                    result.matching_preferences,
                    result.matching_evidence,
                    result.avoided_matches,
                ),
                "matching_preferences": list(result.matching_preferences),
                "matching_genres": list(result.matching_genres),
                "matching_evidence": list(result.matching_evidence),
            }
        )

    ranked.sort(key=rank_sort_key, reverse=True)
    ranked = dedupe_ranked_items(ranked)
    return ranked[:limit]
