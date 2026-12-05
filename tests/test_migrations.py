from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def migration_config(database_file: Path) -> Config:
    config = Config(str(REPOSITORY_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPOSITORY_ROOT / "alembic"))
    url = f"sqlite:///{database_file.as_posix()}"
    config.set_main_option("sqlalchemy.url", url)
    assert config.get_main_option("sqlalchemy.url").startswith("sqlite:///")
    return config


def test_additive_migration_preserves_existing_sky_pride_record(tmp_path):
    database_file = tmp_path / "existing_schema.sqlite3"
    config = migration_config(database_file)

    command.upgrade(config, "0001_baseline")

    engine = create_engine(f"sqlite:///{database_file.as_posix()}")
    with engine.begin() as connection:
        result = connection.execute(
            text(
                "INSERT INTO users "
                "(username, email, hashed_password, is_active) "
                "VALUES (:username, :email, :hashed_password, :is_active)"
            ),
            {
                "username": "migration_reader",
                "email": "migration@example.test",
                "hashed_password": "test-only-hash",
                "is_active": True,
            },
        )
        user_id = result.lastrowid
        connection.execute(
            text(
                "INSERT INTO books "
                "(title, author, description, source, external_id, status) "
                "VALUES (:title, :author, :description, :source, :external_id, :status)"
            ),
            {
                "title": "SKY PRIDE",
                "author": "Migration Test Author",
                "description": "Seeded only in this isolated test database.",
                "source": "royalroad",
                "external_id": "migration-sky-pride",
                "status": "Want to Read",
            },
        )
        connection.execute(
            text(
                "INSERT INTO books "
                "(id, title, author, description, source, external_id, status) "
                "VALUES (7, :title, :author, :description, :source, :external_id, :status)"
            ),
            {
                "title": "Sky Pride",
                "author": "Manual Author",
                "description": "Second independent catalog record.",
                "source": "manual",
                "external_id": None,
                "status": None,
            },
        )
        connection.execute(
            text(
                "INSERT INTO user_profiles "
                "(user_id, display_name, preferred_language) "
                "VALUES (:user_id, :display_name, :preferred_language)"
            ),
            {
                "user_id": user_id,
                "display_name": "Existing profile",
                "preferred_language": "en",
            },
        )

    command.upgrade(config, "head")

    inspector = inspect(engine)
    assert {
        "user_library_entries",
        "genres",
        "user_preferred_genres",
        "themes",
        "tags",
        "book_genres",
        "book_themes",
        "book_tags",
    }.issubset(set(inspector.get_table_names()))
    assert "reading_preferences" in {
        column["name"] for column in inspector.get_columns("user_profiles")
    }

    with engine.connect() as connection:
        books = connection.execute(
            text(
                "SELECT id, title, source, external_id, status FROM books "
                "WHERE title LIKE '%Sky Pride%' ORDER BY id"
            )
        ).all()
        book_count = connection.execute(text("SELECT COUNT(*) FROM books")).scalar_one()
        untouched_metadata = connection.execute(
            text(
                "SELECT COUNT(*) FROM books WHERE tone IS NULL AND pacing IS NULL "
                "AND length_category IS NULL"
            )
        ).scalar_one()
        metadata_link_count = sum(
            connection.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
            for table in ("book_genres", "book_themes", "book_tags")
        )
        library_count = connection.execute(
            text("SELECT COUNT(*) FROM user_library_entries")
        ).scalar_one()
        profile = connection.execute(
            text("SELECT display_name, reading_preferences FROM user_profiles")
        ).one()

    assert [(book.id, book.title, book.source, book.external_id, book.status) for book in books] == [
        (1, "SKY PRIDE", "royalroad", "migration-sky-pride", "Want to Read"),
        (7, "Sky Pride", "manual", None, None),
    ]
    assert book_count == 2
    assert untouched_metadata == 2
    assert metadata_link_count == 0
    assert library_count == 0
    assert profile.display_name == "Existing profile"
    assert profile.reading_preferences is None
    engine.dispose()


def test_alembic_builds_schema_on_empty_isolated_database(tmp_path):
    database_file = tmp_path / "empty_schema.sqlite3"
    config = migration_config(database_file)

    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_file.as_posix()}")
    tables = set(inspect(engine).get_table_names())
    assert {
        "users",
        "user_profiles",
        "books",
        "genres",
        "user_preferred_genres",
        "user_library_entries",
        "alembic_version",
        "themes",
        "tags",
        "book_genres",
        "book_themes",
        "book_tags",
    }.issubset(tables)
    engine.dispose()
    command.check(config)
