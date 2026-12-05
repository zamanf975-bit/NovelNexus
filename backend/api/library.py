import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user
from backend.core.database import get_db
from backend.core.logging_config import get_logger
from backend.schemas.book import (
    LibraryEntryCreate,
    LibraryEntryResponse,
    LibraryEntryUpdate,
)
from backend.services.book_service import get_book_by_id
from backend.services.library_service import (
    add_book_to_library,
    get_library_entry,
    get_user_library,
    remove_library_entry,
    update_library_entry,
)
from database.models.user import User


router = APIRouter(prefix="/library", tags=["Personal Library"])
logger = get_logger("novelnexus.backend.library")


@router.get("/", response_model=list[LibraryEntryResponse])
def list_library(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_user_library(db, current_user.id)


@router.post(
    "/{book_id}",
    response_model=LibraryEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_to_library(
    book_id: int,
    entry_data: LibraryEntryCreate = LibraryEntryCreate(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if get_book_by_id(db, book_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found",
        )

    try:
        return add_book_to_library(db, current_user.id, book_id, entry_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    except IntegrityError as exc:
        db.rollback()
        logger.warning(
            "Database operation failed operation=library_add error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This book is already in your library.",
        )


@router.get("/{book_id}", response_model=LibraryEntryResponse)
def read_library_entry(
    book_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = get_library_entry(db, current_user.id, book_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library entry not found",
        )
    return entry


@router.patch("/{book_id}", response_model=LibraryEntryResponse)
def edit_library_entry(
    book_id: int,
    entry_data: LibraryEntryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = get_library_entry(db, current_user.id, book_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library entry not found",
        )
    return update_library_entry(db, entry, entry_data)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_library_entry(
    book_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = get_library_entry(db, current_user.id, book_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library entry not found",
        )
    remove_library_entry(db, entry)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
