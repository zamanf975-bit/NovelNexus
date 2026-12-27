"""Add opt-in 1:1 book_details provenance table (Phase L2.2, Option B).

Revision ID: 0005_book_details
Revises: 0004_google_auth

Design notes:
- Separate ``book_details`` table (approved Option B); the hot ``books``
  table and all existing queries are untouched.
- Every column nullable: existing books have no details row and remain
  valid; unknown seed metadata is preserved verbatim by the importer.
- ``book_id`` is PK + FK with ON DELETE CASCADE, matching the existing
  association tables; ORM cascade lives on the models.
- ``confidence`` restricted to the seed vocabulary by CHECK constraint.
- Unique index on ``seed_work_id``: provenance lookup key for idempotent
  re-import; multiple NULLs (non-seed rows) are exempt by SQL semantics.
  No other indexes: platform/status/language are low-cardinality and have
  no current query demanding an index.
- Downgrade drops the table only; no existing data is touched either way.
"""

from alembic import op
import sqlalchemy as sa


revision = "0005_book_details"
down_revision = "0004_google_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "book_details",
        sa.Column(
            "book_id",
            sa.Integer(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("canonical_url", sa.String(length=500), nullable=True),
        sa.Column("metadata_url", sa.String(length=500), nullable=True),
        sa.Column("protagonist_gender", sa.String(length=20), nullable=True),
        sa.Column("protagonist_characteristics", sa.Text(), nullable=True),
        sa.Column("power_system", sa.Text(), nullable=True),
        sa.Column("publication_status", sa.String(length=30), nullable=True),
        sa.Column("original_language", sa.String(length=60), nullable=True),
        sa.Column("platform", sa.String(length=60), nullable=True),
        sa.Column("alternative_titles", sa.JSON(), nullable=True),
        sa.Column("seed_work_id", sa.String(length=100), nullable=True),
        sa.Column("verification_status", sa.String(length=30), nullable=True),
        sa.Column("confidence", sa.String(length=20), nullable=True),
        sa.Column("verified_at", sa.Date(), nullable=True),
        sa.CheckConstraint(
            "confidence IS NULL OR confidence IN ('high', 'medium', 'low')",
            name="ck_book_details_confidence",
        ),
    )
    op.create_index(
        "ix_book_details_seed_work_id",
        "book_details",
        ["seed_work_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_book_details_seed_work_id", table_name="book_details")
    op.drop_table("book_details")
