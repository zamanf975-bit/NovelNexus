
import os

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.core.config import settings


# Base class for future database models (shared across backends)
class Base(DeclarativeBase):
    pass


db_backend = os.environ.get("DB_BACKEND", "mysql").lower()


def database_url() -> URL:
    """Return the SQLAlchemy URL for the configured backend.

    Used by Alembic (alembic/env.py) to resolve the connection string when no
    explicit URL is supplied. Mirrors the engine construction so migrations
    target the same database the application uses.
    """
    if db_backend == "postgresql":
        from backend.core.database_postgres import get_postgres_url

        return get_postgres_url()

    return URL.create(
        drivername="mysql+pymysql",
        username=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
        query={"charset": "utf8mb4"},
    )


def _build_mysql_engine():
    database_url = URL.create(
        drivername="mysql+pymysql",
        username=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
        query={"charset": "utf8mb4"},
    )
    return create_engine(
        database_url,
        pool_pre_ping=True,
        echo=settings.debug,
        hide_parameters=True,
    )


if db_backend == "postgresql":
    # Reuse the isolated PostgreSQL configuration (Supabase).
    # Credentials are read from PG_USER / PG_PASSWORD environment variables.
    from backend.core.database_postgres import (
        get_db as _pg_get_db,
        get_engine as _pg_get_engine,
        get_session_local as _pg_get_session_local,
    )

    engine = _pg_get_engine()
    SessionLocal = _pg_get_session_local()
    get_db = _pg_get_db

    def test_connection():
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            return result.scalar()

else:
    # MySQL (default) — existing configuration, preserved as rollback option.
    engine = _build_mysql_engine()

    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    def test_connection():
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            return result.scalar()

    def get_db():
        db = SessionLocal()

        try:
            yield db
        finally:
            db.close()

