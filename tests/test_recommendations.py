import sys
from pathlib import Path
from types import SimpleNamespace

import streamlit as st
from streamlit.testing.v1 import AppTest
from backend.services.recommendation_scoring import score_book

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from services import api_client


def test_scoring_returns_normalized_preference_matches_and_evidence():
    book = SimpleNamespace(
        title="A Journey Home",
        description="A hopeful fantasy about found family and old magic.",
    )

    result = score_book(
        book,
        ["Fantasy", "Mystery"],
        {
            "preferred_themes": ["found family"],
            "preferred_tones": ["hopeful"],
        },
    )

    # 81.25 under the Phase L2.1 weights (genres 0.30, themes 0.40, tones
    # 0.10): (0.30*1/2 + 0.40*1 + 0.10*1) / 0.80 = 0.8125. Was 78.12 under the
    # previous 0.35/0.35 genre/theme split.
    assert result.score == 81.25
    assert result.matching_genres == ("Fantasy",)
    assert result.matching_preferences == (
        "preferred genre: Fantasy",
        "preferred themes: found family",
        "preferred tones: hopeful",
    )
    assert result.avoided_matches == ()


def test_scoring_rejects_explicit_avoided_content():
    book = SimpleNamespace(title="Dark Fantasy", description="Graphic violence throughout.")

    result = score_book(
        book,
        ["Fantasy"],
        {"content_to_avoid": ["graphic violence", "body horror"]},
    )

    # Hard constraint: a violating candidate scores 0 and must be excluded,
    # never merely penalized into still being recommendable.
    assert result.score == 0.0
    assert result.positive_score == 0.0
    assert result.matching_preferences == ()
    assert result.avoided_matches == ("graphic violence",)


def test_scoring_handles_missing_metadata_and_empty_preferences():
    book = SimpleNamespace(title="Untitled", description=None)

    assert score_book(book, [], {}).score == 0
    assert score_book(book, ["Fantasy"], {}).score == 0


def test_structured_genre_preference_uses_metadata_without_double_counting():
    book = SimpleNamespace(
        title="Fantasy Tale",
        description="Fantasy adventures in a magical realm.",
        genres=[SimpleNamespace(name="Fantasy")],
        themes=[],
        tags=[],
    )

    result = score_book(book, ["Fantasy"], {})

    assert result.score == 100
    assert result.matching_genres == ("Fantasy",)
    assert len(result.matching_evidence) == 1
    assert "book genre metadata" in result.matching_evidence[0]


def test_structured_theme_and_description_fallback_are_both_supported():
    structured = SimpleNamespace(
        title="An Untitled Story",
        description=None,
        genres=[],
        themes=[SimpleNamespace(name="Found Family")],
        tags=[],
    )
    structured_result = score_book(structured, [], {"preferred_themes": ["Found Family"]})
    assert structured_result.score == 100
    assert "book theme metadata" in structured_result.matching_evidence[0]

    fallback = SimpleNamespace(
        title="An Untitled Story",
        description="An adventure about found family.",
        genres=[],
        themes=[],
        tags=[],
    )
    fallback_result = score_book(fallback, [], {"preferred_themes": ["Found Family"]})
    assert fallback_result.score == 100
    assert "title/description fallback" in fallback_result.matching_evidence[0]


def test_tone_pacing_and_length_metadata_match_structured_preferences():
    book = SimpleNamespace(
        title="The Story",
        description="",
        genres=[],
        themes=[],
        tags=[],
        tone="Hopeful",
        pacing="Moderate",
        length_category="Epic",
    )
    result = score_book(
        book,
        [],
        {
            "preferred_tones": ["Hopeful"],
            "pacing": "steady",
            "desired_length": "long epic series",
        },
    )

    assert result.score == 100
    assert len(result.matching_preferences) == 3
    assert all("metadata" in evidence for evidence in result.matching_evidence)


def test_avoided_structured_tag_rejects_candidate():
    book = SimpleNamespace(
        title="Fantasy Adventure",
        description="Contains graphic violence.",
        genres=[SimpleNamespace(name="Fantasy")],
        themes=[],
        tags=[SimpleNamespace(name="Graphic Violence")],
    )
    result = score_book(
        book,
        ["Fantasy"],
        {"content_to_avoid": ["graphic violence"]},
    )
    assert result.score == 0.0
    assert result.avoided_matches == ("graphic violence",)


def test_recommendations_are_authenticated_ranked_and_exclude_own_library(
    client, auth_headers
):
    assert client.get("/recommendations/").status_code == 401

    profile = client.put(
        "/profile/",
        headers=auth_headers,
        json={
            "preferred_genres": ["Fantasy"],
            "reading_preferences": {
                "preferred_themes": ["found family"],
                "content_to_avoid": ["graphic violence"],
            },
        },
    )
    assert profile.status_code == 200

    saved = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "Saved Fantasy",
            "description": "Fantasy with found family.",
            "source": "manual",
        },
    )
    candidate = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "A Found Family",
            "description": "A hopeful fantasy story about found family.",
            "source": "manual",
        },
    )
    avoid_match = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "Violent Fantasy",
            "description": "Fantasy with found family and graphic violence.",
            "source": "manual",
        },
    )
    assert all(r.status_code == 201 for r in (saved, candidate, avoid_match))
    assert client.post(
        f"/library/{saved.json()['id']}", headers=auth_headers, json={}
    ).status_code == 201

    response = client.get("/recommendations/?limit=2", headers=auth_headers)

    # The graphic-violence candidate is hard-rejected, so fewer than the
    # requested limit results are returned rather than filling the list.
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert [item["book"]["id"] for item in results] == [candidate.json()["id"]]
    assert "preferred genre: Fantasy" in results[0]["matching_preferences"]
    assert "found family" in results[0]["explanation"]
    assert results[0]["book"]["status"] is None


def test_recommendations_use_only_the_authenticated_users_preferences_and_library(
    client, auth_headers
):
    client.put(
        "/profile/",
        headers=auth_headers,
        json={"preferred_genres": ["Fantasy"]},
    )
    book = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Fantasy Adventure", "source": "manual"},
    )
    assert book.status_code == 201

    registration = client.post(
        "/auth/register",
        json={
            "username": "reader_two",
            "email": "reader.two@example.test",
            "password": "correct-horse-battery-two",
        },
    )
    assert registration.status_code == 201
    login = client.post(
        "/auth/login",
        json={
            "email": "reader.two@example.test",
            "password": "correct-horse-battery-two",
        },
    )
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # A different user's saved copy does not hide the shared book from this user.
    assert client.post(
        f"/library/{book.json()['id']}", headers=other_headers, json={}
    ).status_code == 201
    response = client.get("/recommendations/", headers=auth_headers)

    assert response.status_code == 200
    assert [entry["book"]["id"] for entry in response.json()] == [book.json()["id"]]
    assert response.json()[0]["matching_genres"] == ["Fantasy"]


def test_recommendations_empty_profile_and_limit_validation(client, auth_headers):
    assert client.get("/recommendations/", headers=auth_headers).json() == []
    assert client.get("/recommendations/?limit=0", headers=auth_headers).status_code == 422
    assert client.get("/recommendations/?limit=51", headers=auth_headers).status_code == 422


def test_discover_renders_personalized_recommendation(monkeypatch):
    calls = []
    monkeypatch.setattr(
        api_client,
        "get_recommendations",
        lambda token, limit=10: calls.append((token, limit)) or [
            {
                "book": {
                    "id": 42,
                    "title": "The Fantasy Journey",
                    "author": "A. Reader",
                    "source": "manual",
                    "cover_url": None,
                },
                "score": 87.5,
                "explanation": "Matches preferred genre: Fantasy.",
                "matching_preferences": ["preferred genre: Fantasy"],
                "matching_genres": ["Fantasy"],
            }
        ],
    )
    monkeypatch.setattr(api_client, "get_books", lambda *args, **kwargs: [])

    app = AppTest.from_file(str(FRONTEND_DIR / "app.py"))
    app.session_state["access_token"] = "test-token"
    app.session_state["current_user"] = {"username": "reader", "email": "reader@example.test"}
    app.session_state["main_navigation"] = "Discover"
    app.run(timeout=30)

    assert not app.exception
    assert calls == [("test-token", 4)]
    displayed_text = "\n".join(
        str(node.value)
        for collection_name in ("title", "subheader", "caption", "markdown", "info")
        for node in getattr(app, collection_name, [])
    )
    assert "Personalized recommendations" in displayed_text
    assert "The Fantasy Journey" in displayed_text
    assert "Matches preferred genre: Fantasy." in displayed_text


def test_discover_existing_catalog_card_exposes_metadata_editor(monkeypatch):
    monkeypatch.setattr(api_client, "get_recommendations", lambda *args, **kwargs: [])
    monkeypatch.setattr(
        api_client,
        "get_books",
        lambda *args, **kwargs: [
            {
                "id": 24,
                "title": "Editable Catalog Book",
                "author": "Catalog Author",
                "source": "manual",
                "description": "Existing catalog entry.",
                "cover_url": None,
                "status": None,
                "genres": ["Fantasy"],
                "themes": ["Survival"],
                "tags": ["Progression"],
                "tone": "Hopeful",
                "pacing": "Moderate",
                "length_category": "Long",
            }
        ],
    )

    app = AppTest.from_file(str(FRONTEND_DIR / "app.py"))
    app.session_state["access_token"] = "test-token"
    app.session_state["current_user"] = {"username": "reader", "email": "reader@example.test"}
    app.session_state["main_navigation"] = "Discover"
    app.run(timeout=30)

    assert not app.exception
    assert any("Editable Catalog Book" in str(node.value) for node in app.subheader)
    assert len(app.expander) >= 2
    assert {node.label for node in app.multiselect} >= {"Genres", "Themes", "Tags"}


# Rate limiting tests for recommendations search
def test_recommendations_search_rate_limit_per_user(client, auth_headers):
    """Test that recommendations search is rate limited per user (20 requests per minute)."""
    # Make 20 requests - should all succeed
    for i in range(20):
        response = client.post(
            "/recommendations/search",
            headers=auth_headers,
            json={"query": f"fantasy book {i}", "limit": 5},
        )
        # Could be 200 (success) or 500 (if semantic fails and falls back)
        # The important thing is it's not 429 yet
        assert response.status_code != 429, f"Request {i} was rate limited unexpectedly"

    # 21st request should be rate limited
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy book", "limit": 5},
    )
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]
    assert "Retry-After" in response.headers
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    assert "X-RateLimit-Reset" in response.headers


def test_recommendations_search_rate_limit_separate_users(client, auth_headers):
    """Test that rate limits are separate per user."""
    # Exhaust limit for first user
    for i in range(20):
        client.post(
            "/recommendations/search",
            headers=auth_headers,
            json={"query": f"book {i}", "limit": 5},
        )

    # Create second user
    registration = client.post(
        "/auth/register",
        json={
            "username": "reader_two",
            "email": "reader.two@test.com",
            "password": "password123",
        },
    )
    assert registration.status_code == 201
    login = client.post(
        "/auth/login",
        json={"email": "reader.two@test.com", "password": "password123"},
    )
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Second user should have full limit available
    response = client.post(
        "/recommendations/search",
        headers=other_headers,
        json={"query": "fantasy", "limit": 5},
    )
    assert response.status_code != 429


def test_recommendations_search_rate_limit_headers_on_success(client, auth_headers):
    """Test that rate limit headers are present on successful search responses."""
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy", "limit": 5},
    )
    assert response.status_code != 429
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    assert "X-RateLimit-Reset" in response.headers
