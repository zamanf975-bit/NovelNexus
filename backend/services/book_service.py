
import re

from sqlalchemy.orm import Session, selectinload
from sqlalchemy import and_, func, or_

from database.models.book import Book
from database.models.library import UserLibraryEntry
from database.models.library import Genre
from database.models.catalog_metadata import Tag, Theme
from backend.schemas.book import BookCreate, BookResponse, BookUpdate


def _metadata_slug(name: str) -> str:
    slug = re.sub(r"[^\w-]+", "-", name.casefold(), flags=re.UNICODE)
    return re.sub(r"-+", "-", slug).strip("-")


def _get_or_create_terms(db: Session, model, names: list[str]):
    terms = []
    for name in names:
        slug = _metadata_slug(name)
        term = db.query(model).filter(model.slug == slug).first()
        if term is None:
            term = model(name=name, slug=slug)
            db.add(term)
            db.flush()
        terms.append(term)
    return terms



def create_book(db: Session, book_data: BookCreate):

    duplicate_conditions = [
        (
            func.lower(Book.title) == book_data.title.strip().lower()
        ) & (
            func.lower(func.coalesce(Book.author, ""))
            == (book_data.author or "").strip().lower()
        )
    ]

    if book_data.external_id:
        duplicate_conditions.append(
            Book.external_id == book_data.external_id
        )

    existing_book = (
        db.query(Book)
        .filter(
            Book.source == book_data.source,
            or_(*duplicate_conditions),
        )
        .first()
    )

    if existing_book:
        raise ValueError("This book already exists in your catalog.")

    values = book_data.model_dump(exclude={"status", "genres", "themes", "tags"})
    book = Book(**values)
    db.add(book)
    book.genres = _get_or_create_terms(db, Genre, book_data.genres)
    book.themes = _get_or_create_terms(db, Theme, book_data.themes)
    book.tags = _get_or_create_terms(db, Tag, book_data.tags)

    db.commit()
    db.refresh(book)

    return book


def update_book_metadata(db: Session, book: Book, update_data: BookUpdate) -> Book:
    values = update_data.model_dump(exclude_unset=True)
    associations = {
        "genres": Genre,
        "themes": Theme,
        "tags": Tag,
    }
    for field, model in associations.items():
        if field in values:
            setattr(book, field, _get_or_create_terms(db, model, values.pop(field) or []))

    for field, value in values.items():
        setattr(book, field, value)

    db.commit()
    db.refresh(book)
    return book



def get_book_by_id(db: Session, book_id: int):
    return (
        db.query(Book)
        .options(
            selectinload(Book.genres),
            selectinload(Book.themes),
            selectinload(Book.tags),
        )
        .filter(Book.id == book_id)
        .first()
    )


def get_all_books(
    db: Session,
    user_id: int | None = None,
    skip: int = 0,
    limit: int = 20,
    genre: str | None = None,
    q: str | None = None,
    sort: str = "desc",
):
    order = Book.id.asc() if sort == "asc" else Book.id.desc()
    if user_id is None:
        query = db.query(Book).options(
            selectinload(Book.genres),
            selectinload(Book.themes),
            selectinload(Book.tags),
        )
        if genre:
            query = query.join(Book.genres).filter(
                func.lower(Genre.name) == genre.strip().lower()
            )
        if q:
            term = f"%{q.strip().lower()}%"
            query = query.filter(
                or_(
                    func.lower(Book.title).like(term),
                    func.lower(func.coalesce(Book.author, "")).like(term),
                )
            )
        books = query.order_by(order).offset(skip).limit(limit).all()
        return [(book, None) for book in books]

    query = db.query(Book, UserLibraryEntry.status).options(
        selectinload(Book.genres),
        selectinload(Book.themes),
        selectinload(Book.tags),
    )
    if genre:
        query = query.join(Book.genres).filter(
            func.lower(Genre.name) == genre.strip().lower()
        )
    if q:
        term = f"%{q.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(Book.title).like(term),
                func.lower(func.coalesce(Book.author, "")).like(term),
            )
        )
    return (
        query.outerjoin(
            UserLibraryEntry,
            and_(
                UserLibraryEntry.book_id == Book.id,
                UserLibraryEntry.user_id == user_id,
            ),
        )
        .order_by(order)
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_book_for_user(db: Session, book_id: int, user_id: int | None = None):
    if user_id is None:
        book = (
            db.query(Book)
            .options(
                selectinload(Book.genres),
                selectinload(Book.themes),
                selectinload(Book.tags),
            )
            .filter(Book.id == book_id)
            .first()
        )
        return (book, None) if book is not None else None

    return (
        db.query(Book, UserLibraryEntry.status)
        .options(
            selectinload(Book.genres),
            selectinload(Book.themes),
            selectinload(Book.tags),
        )
        .outerjoin(
            UserLibraryEntry,
            and_(
                UserLibraryEntry.book_id == Book.id,
                UserLibraryEntry.user_id == user_id,
            ),
        )
        .filter(Book.id == book_id)
        .first()
    )


def make_book_response(book: Book, personal_status: str | None) -> BookResponse:
    response = BookResponse.model_validate(book)
    return response.model_copy(update={"status": personal_status})
