from datetime import datetime
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import Base
from database.models.catalog_metadata import book_genres


class ReadingStatus(str, Enum):
    WANT_TO_READ = "Want to Read"
    READING = "Reading"
    COMPLETED = "Completed"
    ON_HOLD = "On Hold"
    DROPPED = "Dropped"


class UserLibraryEntry(Base):
    __tablename__ = "user_library_entries"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Want to Read', 'Reading', 'Completed', 'On Hold', 'Dropped')",
            name="ck_user_library_entries_status",
        ),
        CheckConstraint(
            "rating IS NULL OR rating BETWEEN 1 AND 5",
            name="ck_user_library_entries_rating",
        ),
        CheckConstraint(
            "chapters_read IS NULL OR chapters_read >= 0",
            name="ck_user_library_entries_chapters_read",
        ),
        Index("ix_user_library_entries_book_id", "book_id"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"),
        primary_key=True,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        default=ReadingStatus.WANT_TO_READ.value,
        server_default=ReadingStatus.WANT_TO_READ.value,
        nullable=False,
    )
    rating: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    chapters_read: Mapped[int | None] = mapped_column(Integer, nullable=True)
    date_added: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    personal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="library_entries")
    book: Mapped["Book"] = relationship(back_populates="library_entries")


class Genre(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

    user_preferences: Mapped[list["UserPreferredGenre"]] = relationship(
        back_populates="genre",
        cascade="all, delete-orphan",
    )
    books: Mapped[list["Book"]] = relationship(
        secondary=book_genres, back_populates="genres"
    )


class UserPreferredGenre(Base):
    __tablename__ = "user_preferred_genres"
    __table_args__ = (Index("ix_user_preferred_genres_genre_id", "genre_id"),)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("user_profiles.user_id", ondelete="CASCADE"),
        primary_key=True,
    )
    genre_id: Mapped[int] = mapped_column(
        ForeignKey("genres.id", ondelete="CASCADE"),
        primary_key=True,
    )

    profile: Mapped["UserProfile"] = relationship(
        back_populates="genre_preferences"
    )
    genre: Mapped[Genre] = relationship(back_populates="user_preferences")
