"""Isolated PostgreSQL database configuration for Supabase migration.

This module is completely separate from backend.core.database (MySQL).
All configuration is read from environment variables. Nothing is written
to .env, and no credentials are stored in this file.

Expected environment variables (none stored here):
  PG_USER        - Supabase PostgreSQL username (required)
  PG_PASSWORD    - Supabase PostgreSQL password (required)
  PG_HOST        - Supabase pooler host (default provided below)
  PG_PORT        - 5432 (default)
  PG_DBNAME      - postgres (default)
  PG_SSLMODE     - require (default)
  PG_CONNECT_TIMEOUT - 15 (default)
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

_engine = None
_SessionLocal = None


def get_postgres_url() -> URL:
    """Build a PostgreSQL connection URL from environment variables."""
    return URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["PG_USER"],
        password=os.environ["PG_PASSWORD"],
        host=os.environ.get("PG_HOST", "aws-0-ap-southeast-1.pooler.supabase.com"),
        port=int(os.environ.get("PG_PORT", "5432")),
        database=os.environ.get("PG_DBNAME", "postgres"),
        query={
            "sslmode": os.environ.get("PG_SSLMODE", "require"),
            "connect_timeout": os.environ.get("PG_CONNECT_TIMEOUT", "15"),
        },
    )


def get_engine():
    """Lazily create and cache the PostgreSQL engine."""
    global _engine
    if _engine is None:
        _engine = create_engine(
            get_postgres_url(),
            pool_pre_ping=True,
            hide_parameters=True,
        )
    return _engine


def get_session_local():
    """Lazily create and cache a sessionmaker bound to the PostgreSQL engine."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
        )
    return _SessionLocal


def get_db():
    """Yield a PostgreSQL session (FastAPI dependency style)."""
    db = get_session_local()()
    try:
        yield db
    finally:
        db.close()
