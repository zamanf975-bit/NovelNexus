import logging
import requests
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, get_current_user_optional
from backend.core.database import get_db
from backend.core.logging_config import get_logger
from backend.schemas.book import BookCreate, BookResponse, BookUpdate
from backend.schemas.book import LibraryEntryCreate
from backend.schemas.book import RoyalRoadImport
from backend.services.royalroad_service import fetch_royalroad_metadata
from backend.services.library_service import add_book_to_library

from backend.services.book_service import (
    create_book,
    get_book_for_user,
    get_all_books,
    make_book_response,
    update_book_metadata,
)
from backend.services.unified_search import search_and_rank
from database.models.user import User
from sqlalchemy.exc import IntegrityError

router = APIRouter(prefix="/books", tags=["Books"])
logger = get_logger("novelnexus.backend.books")


@router.post("/", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def add_book(
    book_data: BookCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        book = create_book(db=db, book_data=book_data)
        personal_status = None
        if book_data.status is not None:
            entry = add_book_to_library(
                db,
                current_user.id,
                book.id,
                LibraryEntryCreate(status=book_data.status),
            )
            personal_status = entry.status
        return make_book_response(book, personal_status)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    except IntegrityError as exc:
        db.rollback()
        logger.warning(
            "Database operation failed operation=book_create error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This book already exists.",
        )


@router.post(
    "/import/royalroad",
    response_model=BookResponse,
    status_code=status.HTTP_201_CREATED,
)
def import_royalroad_book(
    request_data: RoyalRoadImport,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        metadata = fetch_royalroad_metadata(request_data.url)

        book_data = BookCreate(**metadata)
        book = create_book(db=db, book_data=book_data)
        personal_status = None
        if book_data.status is not None:
            entry = add_book_to_library(
                db,
                current_user.id,
                book.id,
                LibraryEntryCreate(status=book_data.status),
            )
            personal_status = entry.status
        return make_book_response(book, personal_status)

    except ValueError as exc:
        logger.warning(
            "Royal Road metadata import failed error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    except requests.RequestException as exc:
        response = getattr(exc, "response", None)
        upstream_status = getattr(response, "status_code", None)
        logger.warning(
            "Royal Road metadata request failed error_type=%s upstream_status=%s",
            type(exc).__name__,
            upstream_status,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not retrieve metadata from Royal Road.",
        )



@router.get("/", response_model=list[BookResponse] | dict)
def list_books(
    skip: int = 0,
    offset: int | None = None,
    limit: int = 20,
    genre: str | None = None,
    q: str | None = None,
    sort: str = "desc",
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    # When a natural-language query is provided, use the unified discovery
    # pipeline so catalog search uses the same retrieval, exclusion, and
    # ranking as the recommendation endpoints. Returns verified + potential
    # matches with explanations so the frontend can render evidence-based
    # result cards.
    if q and q.strip():
        result = search_and_rank(
            db=db,
            query=q.strip(),
            limit=limit,
            user_id=current_user.id if current_user else None,
            genre_filter=genre,
        )

        def _enrich(rec: dict) -> dict:
            return {
                "book": make_book_response(rec["book"], None),
                "score": rec["score"],
                "explanation": rec["explanation"],
                "matching_preferences": rec["matching_preferences"],
                "matching_genres": rec["matching_genres"],
                "matching_evidence": rec["matching_evidence"],
                "unmet_requirements": rec["unmet_requirements"],
                "is_potential": rec.get("is_potential", False),
            }

        return {
            "recommendations": [_enrich(r) for r in result.get("recommendations", [])],
            "potential_matches": [_enrich(r) for r in result.get("potential_matches", [])],
            "message": result.get("message"),
            "mode": result.get("mode"),
        }

    # Support both `skip` (legacy) and `offset` (common client convention).
    # When `offset` is provided it takes precedence; `skip` remains valid.
    effective_skip = offset if offset is not None else skip
    rows = get_all_books(
        db=db,
        user_id=current_user.id if current_user else None,
        skip=effective_skip,
        limit=limit,
        genre=genre,
        q=q,
        sort=sort,
    )
    return [make_book_response(book, personal_status) for book, personal_status in rows]


@router.get("/{book_id}", response_model=BookResponse)
def read_book(
    book_id: int,
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    row = get_book_for_user(
        db=db,
        book_id=book_id,
        user_id=current_user.id if current_user else None,
    )

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found",
        )

    book, personal_status = row
    return make_book_response(book, personal_status)


@router.patch("/{book_id}", response_model=BookResponse)
def edit_book_metadata(
    book_id: int,
    book_data: BookUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = get_book_for_user(db, book_id, current_user.id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found",
        )

    book, personal_status = row
    try:
        book = update_book_metadata(db, book, book_data)
    except IntegrityError as exc:
        db.rollback()
        logger.warning(
            "Database operation failed operation=book_metadata_update error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not update book metadata.",
        )

    return make_book_response(book, personal_status)
