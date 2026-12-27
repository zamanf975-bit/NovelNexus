from datetime import datetime
from types import SimpleNamespace

from backend.services.recommendation_scoring import score_book
from backend.services.semantic_embedding import FastEmbedProvider, MODEL_NAME
from backend.services.semantic_recommendation_service import (
    build_book_document,
    rank_books,
)
from backend.services import semantic_recommendation_service as semantic_service


class FakeEmbedder:
    def embed(self, texts):
        vectors = []
        for text in texts:
            normalized = text.casefold()
            if normalized.startswith("query:") or "dragon" in normalized:
                vectors.append([1.0, 0.0])
            else:
                vectors.append([0.7, (1.0 - 0.7**2) ** 0.5])
        return vectors


class ControlledEmbedder:
    def __init__(self, similarities_by_title, query_vectors=None):
        self.similarities_by_title = similarities_by_title
        self.query_vectors = query_vectors or {}

    def embed(self, texts):
        query = texts[0].removeprefix("query: ")
        vectors = [self.query_vectors.get(query, [1.0, 0.0])]
        for passage in texts[1:]:
            title = passage.splitlines()[0].removeprefix("passage: Title: ")
            similarity = self.similarities_by_title[title]
            vectors.append([similarity, (1.0 - similarity**2) ** 0.5])
        return vectors


def test_fastembed_provider_does_not_load_model_until_first_embed():
    provider = FastEmbedProvider()
    assert provider._model is None
    assert MODEL_NAME == "BAAI/bge-small-en-v1.5"


def catalog_book(
    book_id,
    title,
    *,
    description=None,
    author="Test Author",
    genres=None,
    themes=None,
    tags=None,
    tone=None,
    pacing=None,
    length_category=None,
):
    now = datetime(2026, 1, 1)
    return SimpleNamespace(
        id=book_id,
        title=title,
        author=author,
        description=description,
        source="manual",
        external_id=None,
        cover_url=None,
        genres=genres or [],
        themes=themes or [],
        tags=tags or [],
        tone=tone,
        pacing=pacing,
        length_category=length_category,
        status=None,
        created_at=now,
        updated_at=now,
    )


def test_book_document_uses_available_metadata_and_omits_chapter_content():
    book = catalog_book(
        1,
        "Dragon Academy",
        author="A. Author",
        genres=[SimpleNamespace(name="Fantasy")],
        themes=[SimpleNamespace(name="Found Family")],
        tags=[SimpleNamespace(name="Progression")],
        tone="Hopeful",
        pacing="Fast",
        length_category="Long",
    )
    document = build_book_document(book)
    assert "Title: Dragon Academy" in document
    assert "Author: A. Author" in document
    assert "Genres: Fantasy" in document
    assert "Themes: Found Family" in document
    assert "Tags: Progression" in document
    assert "Tone: Hopeful" in document
    assert "Pacing: Fast" in document
    assert "Length: Long" in document
    assert "chapter" not in document.casefold()


def test_semantic_and_hybrid_ranking_use_semantic_signal_and_profile_score():
    dragon = catalog_book(1, "Dragon Academy", description="A magical school.")
    preferred_but_unrelated = catalog_book(
        2,
        "Quiet Village",
        description="A story about a village.",
        genres=[SimpleNamespace(name="Fantasy")],
    )

    results = rank_books(
        "I want a dragon story",
        [preferred_but_unrelated, dragon],
        ["Fantasy"],
        {},
        FakeEmbedder(),
        10,
    )

    assert [item["book"].id for item in results] == [1, 2]
    assert results[0]["score"] == 70
    assert results[1]["score"] == 40
    assert "cosine similarity uses" in results[0]["matching_evidence"][0]
    assert "probability" not in results[0]["explanation"].casefold()


def test_missing_book_description_is_safe():
    results = rank_books(
        "dragon adventure",
        [catalog_book(1, "Dragon Rider", description=None)],
        [],
        {},
        FakeEmbedder(),
        10,
    )
    assert len(results) == 1
    assert results[0]["book"].description is None


def test_content_to_avoid_rejects_candidate_even_without_positive_profile_preferences():
    book = catalog_book(1, "Dragon Story with Body Horror")
    preference_score = score_book(book, [], {"content_to_avoid": ["body horror"]})
    assert preference_score.score == 0
    assert preference_score.avoided_matches == ("body horror",)

    results = rank_books(
        "dragon story",
        [book],
        [],
        {"content_to_avoid": ["body horror"]},
        FakeEmbedder(),
        10,
    )
    # Hard rejection applies regardless of semantic similarity: no results
    # are returned instead of a penalized-but-still-ranked candidate.
    assert results == []


def test_single_low_similarity_candidate_is_not_recommended():
    book = catalog_book(1, "Low Similarity")
    results = rank_books(
        "unrelated query",
        [book],
        [],
        {},
        ControlledEmbedder({book.title: 0.649}),
        10,
    )
    assert results == []


def test_single_high_similarity_candidate_does_not_get_100_automatically():
    book = catalog_book(1, "Strong Match")
    results = rank_books(
        "specific query",
        [book],
        [],
        {},
        ControlledEmbedder({book.title: 0.90}),
        10,
    )
    assert len(results) == 1
    assert results[0]["score"] == 50.0


def test_two_candidates_use_fixed_cosine_scores_and_sort_by_hybrid_score():
    close_match = catalog_book(1, "Close Match")
    weaker_match = catalog_book(2, "Weaker Match")
    results = rank_books(
        "query",
        [weaker_match, close_match],
        [],
        {},
        ControlledEmbedder({close_match.title: 0.90, weaker_match.title: 0.80}),
        10,
    )
    assert [item["book"].id for item in results] == [1, 2]
    assert [item["score"] for item in results] == [50.0, 30.0]


def test_candidate_below_threshold_is_excluded_even_with_profile_match():
    book = catalog_book(
        1,
        "Fantasy Match",
        genres=[SimpleNamespace(name="Fantasy")],
    )
    assert rank_books(
        "query",
        [book],
        ["Fantasy"],
        {},
        ControlledEmbedder({book.title: 0.649}),
        10,
    ) == []


def test_different_queries_produce_different_scores_for_same_book():
    book = catalog_book(1, "One Candidate")
    query_vectors = {
        "query alpha": [0.90, (1.0 - 0.90**2) ** 0.5],
        "query beta": [0.75, (1.0 - 0.75**2) ** 0.5],
    }
    provider = ControlledEmbedder(
        {book.title: 1.0},
        query_vectors=query_vectors,
    )
    alpha = rank_books("query alpha", [book], [], {}, provider, 10)
    beta = rank_books("query beta", [book], [], {}, provider, 10)
    assert alpha[0]["score"] == 50.0
    assert beta[0]["score"] == 20.0


def test_profile_contribution_preserved_and_avoided_candidate_rejected():
    book = catalog_book(
        1,
        "Dragon Story with Body Horror",
        genres=[SimpleNamespace(name="Fantasy")],
    )
    provider = ControlledEmbedder({book.title: 0.90})

    without_avoid = rank_books(
        "query", [book], ["Fantasy"], {}, provider, 10
    )[0]
    with_avoid = rank_books(
        "query",
        [book],
        ["Fantasy"],
        {"content_to_avoid": ["body horror"]},
        provider,
        10,
    )

    assert without_avoid["score"] == 80.0
    assert with_avoid == []


def test_empty_result_when_no_candidate_passes_similarity_floor():
    books = [catalog_book(1, "First"), catalog_book(2, "Second")]
    assert rank_books(
        "query",
        books,
        [],
        {},
        ControlledEmbedder({"First": 0.3, "Second": 0.64}),
        10,
    ) == []


def _create_book(client, headers, title, **fields):
    response = client.post(
        "/books/",
        headers=headers,
        json={"title": title, "source": "manual", **fields},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_semantic_search_authentication_query_validation_and_library_exclusion(
    client, auth_headers, monkeypatch
):
    assert client.post(
        "/recommendations/search", json={"query": "dragon"}
    ).status_code == 401
    assert client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "  "},
    ).status_code == 422
    assert client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "x" * 1001},
    ).status_code == 422
    assert client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "dragon", "limit": 51},
    ).status_code == 422

    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", False)
    monkeypatch.setattr(semantic_service, "get_embedding_provider", lambda: FakeEmbedder())
    assert client.put(
        "/profile/",
        headers=auth_headers,
        json={"preferred_genres": []},
    ).status_code == 200
    saved = _create_book(client, auth_headers, "Dragon Already Saved")
    candidate = _create_book(client, auth_headers, "Dragon Academy", description=None)
    _create_book(client, auth_headers, "Quiet Village")
    assert client.post(
        f"/library/{saved['id']}", headers=auth_headers, json={}
    ).status_code == 201

    second_registration = client.post(
        "/auth/register",
        json={
            "username": "semantic_reader_two",
            "email": "semantic.reader.two@example.test",
            "password": "another-test-password",
        },
    )
    assert second_registration.status_code == 201
    second_login = client.post(
        "/auth/login",
        json={
            "email": "semantic.reader.two@example.test",
            "password": "another-test-password",
        },
    )
    second_headers = {
        "Authorization": f"Bearer {second_login.json()['access_token']}"
    }
    assert client.post(
        f"/library/{candidate['id']}", headers=second_headers, json={}
    ).status_code == 201

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "I want a dragon story", "limit": 2},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["mode"] == "semantic"
    result_ids = [item["book"]["id"] for item in data["recommendations"]]
    assert candidate["id"] in result_ids
    assert candidate["id"] + 1 in result_ids
    assert all(item["book"]["id"] != saved["id"] for item in data["recommendations"])


def test_disabled_semantic_search_returns_labeled_deterministic_fallback(
    client, auth_headers, monkeypatch
):
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", False)
    client.put(
        "/profile/",
        headers=auth_headers,
        json={"preferred_genres": ["Fantasy"]},
    )
    book = _create_book(
        client,
        auth_headers,
        "Fantasy Journey",
        genres=["Fantasy"],
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "a dragon adventure"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "deterministic_fallback"
    assert "disabled" in data["message"]
    assert data["recommendations"][0]["book"]["id"] == book["id"]


def test_model_failure_returns_deterministic_fallback_without_logging_query(
    client, auth_headers, monkeypatch, caplog
):
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", False)

    def unavailable_provider():
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(semantic_service, "get_embedding_provider", unavailable_provider)
    client.put(
        "/profile/",
        headers=auth_headers,
        json={"preferred_genres": ["Fantasy"]},
    )
    book = _create_book(
        client,
        auth_headers,
        "Fantasy Journey",
        genres=["Fantasy"],
    )
    query = "private-query-phrase-dragon"
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": query},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "deterministic_fallback"
    assert "unavailable" in data["message"]
    assert data["recommendations"][0]["book"]["id"] == book["id"]
    assert query not in caplog.text


def test_discover_search_form_renders_semantic_results(monkeypatch):
    from pathlib import Path
    import sys

    from streamlit.testing.v1 import AppTest

    frontend_dir = Path(__file__).resolve().parents[1] / "frontend"
    if str(frontend_dir) not in sys.path:
        sys.path.insert(0, str(frontend_dir))
    from services import api_client

    monkeypatch.setattr(api_client, "get_recommendations", lambda *args, **kwargs: [])
    monkeypatch.setattr(api_client, "get_books", lambda *args, **kwargs: [])
    monkeypatch.setattr(
        api_client,
        "search_recommendations",
        lambda token, query, limit: {
            "mode": "semantic",
            "message": None,
            "recommendations": [
                {
                    "book": {
                        "id": 91,
                        "title": "Dragon Academy",
                        "author": "A. Reader",
                        "cover_url": None,
                    },
                    "score": 92.0,
                    "explanation": "Matches your search against catalog metadata.",
                }
            ],
        },
    )

    app = AppTest.from_file(str(frontend_dir / "app.py"))
    app.session_state["access_token"] = "test-token"
    app.session_state["current_user"] = {
        "id": 15,
        "username": "reader",
        "email": "reader@example.test",
    }
    app.session_state["main_navigation"] = "Discover"
    app.run(timeout=30)
    app.text_area(key="semantic_novel_search_query").set_value("dragon story")
    app.button(key="FormSubmitter:semantic_novel_search_form-Search novels").click().run(timeout=30)

    assert not app.exception
    displayed = "\n".join(str(node.value) for node in [*app.title, *app.subheader, *app.caption])
    assert "Dragon Academy" in displayed
