from sqlalchemy.orm import Session, joinedload

from backend.schemas.book import LibraryEntryCreate, LibraryEntryUpdate
from database.models.library import UserLibraryEntry


def add_book_to_library(
    db: Session,
    user_id: int,
    book_id: int,
    entry_data: LibraryEntryCreate,
) -> UserLibraryEntry:
    existing = get_library_entry(db, user_id, book_id)
    if existing is not None:
        raise ValueError("This book is already in your library.")

    values = entry_data.model_dump()
    values["status"] = entry_data.status.value
    entry = UserLibraryEntry(user_id=user_id, book_id=book_id, **values)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_library_entry(
    db: Session,
    user_id: int,
    book_id: int,
) -> UserLibraryEntry | None:
    return (
        db.query(UserLibraryEntry)
        .options(joinedload(UserLibraryEntry.book))
        .filter(
            UserLibraryEntry.user_id == user_id,
            UserLibraryEntry.book_id == book_id,
        )
        .first()
    )


def get_user_library(db: Session, user_id: int) -> list[UserLibraryEntry]:
    return (
        db.query(UserLibraryEntry)
        .options(joinedload(UserLibraryEntry.book))
        .filter(UserLibraryEntry.user_id == user_id)
        .order_by(UserLibraryEntry.date_added.desc())
        .all()
    )


def update_library_entry(
    db: Session,
    entry: UserLibraryEntry,
    entry_data: LibraryEntryUpdate,
) -> UserLibraryEntry:
    update_data = entry_data.model_dump(exclude_unset=True)
    if "status" in update_data:
        update_data["status"] = update_data["status"].value

    for field, value in update_data.items():
        setattr(entry, field, value)

    db.commit()
    db.refresh(entry)
    return entry


def remove_library_entry(db: Session, entry: UserLibraryEntry) -> None:
    db.delete(entry)
    db.commit()
