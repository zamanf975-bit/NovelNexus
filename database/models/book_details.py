"""Optional 1:1 provenance/metadata details for catalog books (Phase L2.2).

Design (approved): a separate ``book_details`` table instead of widening the
hot ``books`` table. Every book remains valid without a details row (the
relationship is optional; existing/manual books simply have none). Details
carry the seed-provenance sidecar fields that have no home on ``books``
(canonical/metadata URLs, protagonist and power-system descriptors,
publication status, original language, platform, alternative titles, and
the verification audit fields), preserving unknown values verbatim
(e.g. ``"unknown"``) rather than manufacturing metadata.

Deletion cascades at both the ORM level (``delete-orphan``) and the database
level (``ON DELETE CASCADE``), matching the existing association tables.
"""

from datetime import date

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import Base

CONFIDENCE_VALUES = ("high", "medium", "low")


class BookDetails(Base):
    __tablename__ = "book_details"
    __table_args__ = (
        CheckConstraint(
            "confidence IS NULL OR confidence IN ('high', 'medium', 'low')",
            name="ck_book_details_confidence",
        ),
        # Provenance rows are looked up by seed work id on re-import/reporting;
        # uniqueness makes a second details row for the same seed record a
        # hard error instead of silent duplication. NULLs (non-seed books,
        # if a row is ever created for them) are exempt by SQL semantics.
        Index("ix_book_details_seed_work_id", "seed_work_id", unique=True),
    )

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"),
        primary_key=True,
    )
    canonical_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    metadata_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    protagonist_gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    protagonist_characteristics: Mapped[str | None] = mapped_column(Text, nullable=True)
    power_system: Mapped[str | None] = mapped_column(Text, nullable=True)
    publication_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    original_language: Mapped[str | None] = mapped_column(String(60), nullable=True)
    platform: Mapped[str | None] = mapped_column(String(60), nullable=True)
    alternative_titles: Mapped[list | None] = mapped_column(JSON, nullable=True)
    seed_work_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    verification_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    confidence: Mapped[str | None] = mapped_column(String(20), nullable=True)
    verified_at: Mapped[date | None] = mapped_column(Date, nullable=True)

    book: Mapped["Book"] = relationship(back_populates="details")  # noqa: F821
