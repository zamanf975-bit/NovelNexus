"""Add personal libraries and normalized profile preferences.

Revision ID: 0002_library_preferences
Revises: 0001_baseline
"""
from alembic import op
import sqlalchemy as sa


revision = "0002_library_preferences"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_profiles",
        sa.Column("reading_preferences", sa.JSON(), nullable=True),
    )

    op.create_table(
        "genres",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("name", name="uq_genres_name"),
        sa.UniqueConstraint("slug", name="uq_genres_slug"),
    )

    op.create_table(
        "user_preferred_genres",
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("user_profiles.user_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "genre_id",
            sa.Integer(),
            sa.ForeignKey("genres.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.create_index(
        "ix_user_preferred_genres_genre_id",
        "user_preferred_genres",
        ["genre_id"],
    )

    op.create_table(
        "user_library_entries",
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "book_id",
            sa.Integer(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default="Want to Read",
            nullable=False,
        ),
        sa.Column("rating", sa.SmallInteger(), nullable=True),
        sa.Column("chapters_read", sa.Integer(), nullable=True),
        sa.Column(
            "date_added",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("personal_notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "status IN ('Want to Read', 'Reading', 'Completed', 'On Hold', 'Dropped')",
            name="ck_user_library_entries_status",
        ),
        sa.CheckConstraint(
            "rating IS NULL OR rating BETWEEN 1 AND 5",
            name="ck_user_library_entries_rating",
        ),
        sa.CheckConstraint(
            "chapters_read IS NULL OR chapters_read >= 0",
            name="ck_user_library_entries_chapters_read",
        ),
    )
    op.create_index(
        "ix_user_library_entries_book_id",
        "user_library_entries",
        ["book_id"],
    )


def downgrade() -> None:
    raise RuntimeError(
        "Downgrading would delete library and preference data. "
        "Restore from a verified backup only after explicit approval."
    )
