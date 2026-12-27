"""Phase 2B-1 regression tests: morphology exclusions, work dedupe, query-aware fallback."""

from datetime import datetime
from types import SimpleNamespace

import pytest

from backend.services.recommendation_scoring import score_book
from backend.services.semantic_recommendation_service import rank_books
from backend.services.work_dedupe import dedupe_ranked_items


def _book(book_id, title, description, *, author="Test Author", genres=None, tags=None):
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
        themes=[],
        tags=tags or [],
        tone=None,
        pacing=None,
        length_category=None,
        status=None,
        created_at=now,
        updated_at=now,
    )


class _AllSimilarEmbedder:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


# ---------------------------------------------------------------------------
# FIX 1 — morphology-aware cultivation matching
# ---------------------------------------------------------------------------

CRADLE_DESC = (
    "A progression fantasy series about a young man cultivating power "
    "in a world of sacred arts."
)


def test_cradle_cultivating_is_rejected_for_cultivation_exclusion():
    book = _book(8, "Cradle", CRADLE_DESC, author="Will Wight")
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.score == 0.0
    assert result.avoided_matches == ("cultivation",)


@pytest.mark.parametrize(
    "form",
    ["cultivation", "cultivate", "cultivates", "cultivating", "cultivated",
     "cultivator", "cultivators", "xianxia", "wuxia"],
)
def test_cultivation_word_forms_rejected(form):
    book = _book(1, "Tale", f"A fantasy novel about {form} and power.")
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.score == 0.0
    assert result.avoided_matches == ("cultivation",)


def test_cultivation_free_not_rejected():
    book = _book(1, "Clean Tale", "A cultivation-free fantasy adventure about friendship.")
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.avoided_matches == ()
    assert result.score > 0


def test_negated_cultivation_mentions_not_rejected():
    for desc in [
        "A fantasy adventure with no cultivation, only swordplay.",
        "A fantasy adventure without cultivation or sects.",
        "A fantasy adventure, not cultivation but exploration.",
    ]:
        book = _book(1, "Tale", desc)
        result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
        assert result.avoided_matches == (), desc
        assert result.score > 0


def test_no_cultivation_evidence_remains_eligible():
    book = _book(1, "Dragon Mystery", "A fantasy mystery novel about a dragon and a thief.")
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.score > 0
    assert result.avoided_matches == ()


def test_resembling_words_are_not_false_positives():
    # Ordinary words sharing a prefix/substring with "cultivation" must not match.
    book = _book(
        1,
        "Farm Story",
        "A fantasy story about agriculture, culture, and a village cult leader.",
    )
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.avoided_matches == ()
    assert result.score > 0


def test_xianxia_exclusion_applies_whole_family():
    book = _book(1, "Sect Path", "A fantasy novel about cultivation realms and sects.")
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["xianxia"]})
    assert result.score == 0.0
    assert result.avoided_matches == ("xianxia",)


# ---------------------------------------------------------------------------
# FIX 2 — work-level deduplication
# ---------------------------------------------------------------------------

def test_rank_books_dedupes_duplicate_editions():
    # id=1 short edition vs id=7 long edition of the same work (Sky Pride audit case).
    short = _book(1, "SKY PRIDE", "A fantasy story about Tian and cultivation.", author="Warby Picus")
    long = _book(
        7,
        "Sky Pride",
        "A fantasy story about Tian who defies fate, survives impossible hardships, "
        "trains under a mysterious grandfather figure, and grows stronger through "
        "a long journey of progression and discovery across a vast world.",
        author="Warby Picus",
    )
    results = rank_books(
        "fantasy story", [short, long], ["Fantasy"], {}, _AllSimilarEmbedder(), 10
    )
    assert len(results) == 1
    # Representative = most complete edition (longer description), deterministically.
    assert results[0]["book"].id == 7


def test_rank_books_does_not_merge_conflicting_authors():
    a = _book(1, "Dragon Tale", "A fantasy tale of dragons.", author="Author One")
    b = _book(2, "Dragon Tale", "A fantasy tale of dragons.", author="Author Two")
    results = rank_books("fantasy tale", [a, b], ["Fantasy"], {}, _AllSimilarEmbedder(), 10)
    assert {item["book"].id for item in results} == {1, 2}


def test_rank_books_does_not_merge_when_both_authors_missing():
    a = _book(1, "Untitled Tale", "A fantasy tale.", author=None)
    b = _book(2, "Untitled Tale", "A fantasy tale.", author=None)
    results = rank_books("fantasy tale", [a, b], ["Fantasy"], {}, _AllSimilarEmbedder(), 10)
    assert len(results) == 2


def test_similar_titles_not_merged():
    a = _book(1, "Sky Pride", "A fantasy story.", author="Warby Picus")
    b = _book(2, "Sky Pride: Part Two", "A fantasy story continues.", author="Warby Picus")
    results = rank_books("fantasy story", [a, b], ["Fantasy"], {}, _AllSimilarEmbedder(), 10)
    assert len(results) == 2


def test_local_and_external_same_work_not_two_slots():
    local_book = _book(7, "Sky Pride", "A fantasy story about Tian.", author="Warby Picus")
    local_item = {
        "book": SimpleNamespace(
            id=7, title="Sky Pride", author="Warby Picus",
            description="A fantasy story about Tian.",
            genres=[], tags=[], themes=[], external_id=None, cover_url=None,
        ),
        "score": 50.0,
    }
    external_item = {
        "external_book": {
            "candidate_id": "openlibrary:OL1",
            "title": "Sky Pride",
            "author": "Warby Picus",
            "description": "A fantasy story about Tian who defies fate and trains hard.",
            "genres": [], "tags": [], "external_id": "OL1", "cover_url": None,
            "source_url": "https://openlibrary.org/works/OL1",
        },
        "score": 40.0,
    }
    deduped = dedupe_ranked_items([local_item, external_item])
    assert len(deduped) == 1
    # External record is more complete (external ref + longer description).
    assert deduped[0] is external_item
    _ = local_book  # fixture parity with rank_books tests


# ---------------------------------------------------------------------------
# FIX 3 — deterministic fallback usefulness
# ---------------------------------------------------------------------------

def _make_book_api(client, headers, title, description):
    response = client.post(
        "/books/",
        headers=headers,
        json={"title": title, "description": description, "source": "manual"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _deterministic(monkeypatch):
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", False)
    monkeypatch.setattr(
        semantic_service.settings, "semantic_recommendations_enabled", False
    )


def test_empty_profile_deterministic_uses_query_preferences(
    client, auth_headers, monkeypatch
):
    # No PUT /profile/: saved profile is empty (baseline failure condition).
    _deterministic(monkeypatch)
    eligible_id = _make_book_api(
        client, auth_headers, "Dragon Journey",
        "A fantasy progression novel about dragons, magic, and a long journey.",
    )
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy progression novels about dragons and magic", "limit": 5},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "deterministic_fallback"
    assert [item["book"]["id"] for item in payload["recommendations"]] == [eligible_id]


def test_empty_profile_deterministic_enforces_exclusions(
    client, auth_headers, monkeypatch
):
    _deterministic(monkeypatch)
    cradle_id = _make_book_api(client, auth_headers, "Cradle", CRADLE_DESC)
    eligible_id = _make_book_api(
        client, auth_headers, "Dragon Mystery",
        "A fantasy mystery novel about a dragon and a clever thief.",
    )
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={
            "query": "fantasy progression novels with mysteries. Exclude cultivation and harem.",
            "limit": 5,
        },
    )
    assert response.status_code == 200, response.text
    ids = [item["book"]["id"] for item in response.json()["recommendations"]]
    assert ids == [eligible_id]
    assert cradle_id not in ids


def test_deterministic_all_excluded_returns_empty_with_reason(
    client, auth_headers, monkeypatch
):
    _deterministic(monkeypatch)
    _make_book_api(client, auth_headers, "Cradle", CRADLE_DESC)
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy novels. Exclude cultivation.", "limit": 5},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["recommendations"] == []
    assert "No eligible" in payload["message"]


def test_deterministic_insufficient_evidence_not_returned(
    client, auth_headers, monkeypatch
):
    _deterministic(monkeypatch)
    _make_book_api(client, auth_headers, "Untitled Book", None)
    eligible_id = _make_book_api(
        client, auth_headers, "Dragon Journey",
        "A fantasy progression novel about dragons and magic.",
    )
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy progression novels about dragons", "limit": 5},
    )
    ids = [item["book"]["id"] for item in response.json()["recommendations"]]
    assert ids == [eligible_id]


def test_deterministic_pool_smaller_than_limit(client, auth_headers, monkeypatch):
    _deterministic(monkeypatch)
    eligible_id = _make_book_api(
        client, auth_headers, "Dragon Journey",
        "A fantasy progression novel about dragons and magic.",
    )
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy progression novels about dragons", "limit": 10},
    )
    ids = [item["book"]["id"] for item in response.json()["recommendations"]]
    assert ids == [eligible_id]  # fewer than limit, never padded


def test_agentic_failure_falls_back_to_query_aware_deterministic(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(
        semantic_service.settings, "semantic_recommendations_enabled", False
    )
    monkeypatch.setattr(
        agentic_service, "search_with_agents",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("synthetic failure")),
    )
    eligible_id = _make_book_api(
        client, auth_headers, "Dragon Journey",
        "A fantasy progression novel about dragons and magic.",
    )
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy progression novels about dragons", "limit": 5},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "deterministic_fallback"
    assert "unavailable" in (payload["message"] or "")
    assert [item["book"]["id"] for item in payload["recommendations"]] == [eligible_id]


def test_semantic_failure_falls_back_to_query_aware_deterministic(
    client, auth_headers, monkeypatch
):
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", False)
    monkeypatch.setattr(
        semantic_service.settings, "semantic_recommendations_enabled", True
    )

    class _BoomProvider:
        def embed(self, texts):
            raise RuntimeError("synthetic embedding failure")

    monkeypatch.setattr(semantic_service, "get_embedding_provider", lambda: _BoomProvider())
    eligible_id = _make_book_api(
        client, auth_headers, "Dragon Journey",
        "A fantasy progression novel about dragons and magic.",
    )
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy progression novels about dragons", "limit": 5},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "deterministic_fallback"
    assert [item["book"]["id"] for item in payload["recommendations"]] == [eligible_id]


def test_deterministic_dedupes_duplicate_editions(
    client, auth_headers, monkeypatch, test_engine
):
    _deterministic(monkeypatch)
    # The API rejects exact duplicate titles, so insert the two editions
    # (mirroring real ids 1/7) directly through the test DB session.
    from sqlalchemy.orm import sessionmaker

    from database.models.book import Book

    Session = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    with Session() as db:
        db.add_all([
            Book(
                title="SKY PRIDE", author="Warby Picus", source="manual",
                description="A short fantasy story about Tian.",
            ),
            Book(
                title="Sky Pride", author="Warby Picus", source="manual",
                description="A fantasy story about Tian who defies fate and trains through many hardships.",
            ),
        ])
        db.commit()
    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy novels about defying fate", "limit": 5},
    )
    titles = [item["book"]["title"] for item in response.json()["recommendations"]]
    assert titles.count("Sky Pride") == 1
