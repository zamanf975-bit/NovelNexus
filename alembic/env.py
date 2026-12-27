from alembic import context
from sqlalchemy import engine_from_config, pool

from backend.core.database import Base
from database.models import (  # noqa: F401
    Book,
    BookDetails,
    Genre,
    Tag,
    Theme,
    User,
    UserLibraryEntry,
    UserPreferredGenre,
    UserProfile,
)


config = context.config
target_metadata = Base.metadata


def database_url() -> str:
    configured_url = config.get_main_option("sqlalchemy.url")
    if configured_url:
        return configured_url

    # Use application configuration only when the Alembic caller has not
    # explicitly supplied a URL (as the isolated migration tests do).
    from backend.core.database import database_url as application_database_url

    return application_database_url().render_as_string(hide_password=False)


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section) or {}
    section["sqlalchemy.url"] = database_url()
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
