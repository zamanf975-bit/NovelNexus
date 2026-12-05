import os

# The application creates its default MySQL engine during import. Point that
# unused engine at an unreachable test-only address before importing the app;
# all API database access is separately overridden with the temporary SQLite
# database below.
os.environ.update(
    {
        "DB_HOST": "127.0.0.1",
        "DB_PORT": "1",
        "DB_NAME": "novelnexus_test_only",
        "DB_USER": "test_only",
        "DB_PASSWORD": "test-only-unused",
        "JWT_SECRET_KEY": "test-only-signing-key-for-local-tests-0123456789",
        "DEBUG": "false",
    }
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.core.database import Base, get_db
from backend.core.rate_limit import _rate_limiter
from backend.main import app
from database.models import Book, User, UserProfile  # noqa: F401


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Reset the in-memory rate limiter before each test."""
    _rate_limiter._buckets.clear()
    yield
    _rate_limiter._buckets.clear()


@pytest.fixture
def test_engine(tmp_path):
    """Create a brand-new SQLite database for one test only."""
    database_file = tmp_path / "novelnexus_test.sqlite3"
    engine = create_engine(
        f"sqlite:///{database_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    assert engine.dialect.name == "sqlite"
    assert database_file.parent == tmp_path

    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(test_engine):
    """Serve the real FastAPI routes with DB calls isolated to SQLite."""
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db():
        with TestingSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def registered_user(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "reader_one",
            "email": "reader@example.test",
            "password": "correct-horse-battery",
        },
    )
    assert response.status_code == 201
    return {
        "username": "reader_one",
        "email": "reader@example.test",
        "password": "correct-horse-battery",
        "id": response.json()["id"],
    }


@pytest.fixture
def auth_headers(client, registered_user):
    response = client.post(
        "/auth/login",
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
