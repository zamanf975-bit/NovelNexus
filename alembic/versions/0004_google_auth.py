"""Add Google Sign-In identity columns to users.

Revision ID: 0004_google_auth
Revises: 0003_structured_book_metadata
"""

from alembic import op
import sqlalchemy as sa


revision = "0004_google_auth"
down_revision = "0003_structured_book_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nullable google_sub keeps every existing password account unchanged.
    with op.batch_alter_table("users", schema=None) as batch:
        batch.add_column(sa.Column("google_sub", sa.String(length=255), nullable=True))
        batch.add_column(
            sa.Column(
                "auth_provider",
                sa.String(length=20),
                nullable=False,
                server_default="password",
            )
        )
        batch.create_index("ix_users_google_sub", ["google_sub"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch:
        batch.drop_index("ix_users_google_sub")
        batch.drop_column("auth_provider")
        batch.drop_column("google_sub")