"""Database orchestration for recommendations; ranking stays pure/testable."""

from sqlalchemy.orm import Session, selectinload

from backend.schemas.book import BookResponse
from backend.services.recommendation_scoring import score_book
from database.models.book import Book
from database.models.library import UserLibraryEntry, UserPreferredGenre
from database.models.user_profile import UserProfile


def _explanation(
    matches: tuple[str, ...],
    evidence: tuple[str, ...],
    avoided: tuple[str, ...],
) -> str:
    parts = []
    if matches:
        parts.append("Matches " + "; ".join(matches) + ".")
    if evidence:
        parts.append("Evidence: " + "; ".join(evidence) + ".")
    if avoided:
        parts.append(
            "Score reduced for matching content you asked to avoid: "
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
        return [], {}, []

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


def get_recommendations(db: Session, user_id: int, limit: int = 10) -> list[dict]:
    preferred_genres, reading_preferences, books = get_recommendation_context(
        db, user_id
    )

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

    ranked.sort(key=lambda item: (item["score"], item["book"].id), reverse=True)
    return ranked[:limit]
