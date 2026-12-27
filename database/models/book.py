
from datetime import datetime

from sqlalchemy import (
    DateTime,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import Base
from database.models.catalog_metadata import book_genres, book_tags, book_themes


class Book(Base):
    __tablename__ = "books"

    __table_args__ = (
        UniqueConstraint(
            "source",
            "external_id",
            name="uq_book_source_external_id",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    author: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    source: Mapped[str] = mapped_column(
        String(100),
        default="manual",
        nullable=False,
    )

    external_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    cover_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    tone: Mapped[str | None] = mapped_column(String(60), nullable=True)
    pacing: Mapped[str | None] = mapped_column(String(20), nullable=True)
    length_category: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # Historical value retained without using it as personal reading state.
    legacy_status: Mapped[str | None] = mapped_column(
        "status",
        String(30),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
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

    library_entries: Mapped[list["UserLibraryEntry"]] = relationship(
        back_populates="book",
        cascade="all, delete-orphan",
    )

    genres: Mapped[list["Genre"]] = relationship(
        secondary=book_genres, back_populates="books"
    )
    themes: Mapped[list["Theme"]] = relationship(
        secondary=book_themes, back_populates="books"
    )
    tags: Mapped[list["Tag"]] = relationship(
        secondary=book_tags, back_populates="books"
    )
    # Optional 1:1 provenance details (Phase L2.2). Books without a details
    # row (all pre-existing/manual books) remain fully valid.
    details: Mapped["BookDetails | None"] = relationship(
        back_populates="book",
        uselist=False,
        cascade="all, delete-orphan",
    )
