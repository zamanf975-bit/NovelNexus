"""Add normalized structured metadata for catalog books.

Revision ID: 0003_structured_book_metadata
Revises: 0002_library_preferences
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_structured_book_metadata"
down_revision = "0002_library_preferences"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nullable scalar fields keep every existing book unchanged.
    op.add_column("books", sa.Column("tone", sa.String(length=60), nullable=True))
    op.add_column("books", sa.Column("pacing", sa.String(length=20), nullable=True))
    op.add_column(
        "books",
        sa.Column("length_category", sa.String(length=20), nullable=True),
    )
    op.create_table(
        "themes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("name", name="uq_themes_name"),
        sa.UniqueConstraint("slug", name="uq_themes_slug"),
    )
    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("name", name="uq_tags_name"),
        sa.UniqueConstraint("slug", name="uq_tags_slug"),
    )

    op.create_table(
        "book_genres",
        sa.Column(
            "book_id",
            sa.Integer(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "genre_id",
            sa.Integer(),
            sa.ForeignKey("genres.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.create_index("ix_book_genres_genre_id", "book_genres", ["genre_id"])

    op.create_table(
        "book_themes",
        sa.Column(
            "book_id",
            sa.Integer(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "theme_id",
            sa.Integer(),
            sa.ForeignKey("themes.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.create_index("ix_book_themes_theme_id", "book_themes", ["theme_id"])

    op.create_table(
        "book_tags",
        sa.Column(
            "book_id",
            sa.Integer(),
            sa.ForeignKey("books.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "tag_id",
            sa.Integer(),
            sa.ForeignKey("tags.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.create_index("ix_book_tags_tag_id", "book_tags", ["tag_id"])


def downgrade() -> None:
    raise RuntimeError(
        "Downgrading would discard structured book metadata. "
        "Restore from a verified backup only after explicit approval."
    )
