import json
from types import SimpleNamespace

import pytest
import requests

from backend.schemas.evaluation import (
    CandidateEvaluationEvidence,
    CandidateEvaluationOutput,
)
from backend.services import royalroad_evidence_service as rrs
from backend.services.novel_evaluation import (
    build_evaluation_input,
    build_suitability_evaluation,
)


FICTION_ID = "21220"


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"status {self.status_code}")

    def json(self):
        return self._payload


def _book(source="royalroad", external_id=FICTION_ID):
    return SimpleNamespace(source=source, external_id=external_id)


def _fiction_payload(overall=4.8, ratings=17749, url="https://www.royalroad.com/fiction/21220"):
    return {
        "id": 21220,
        "url": url,
        "scores": {
            "overall": overall,
            "style": 4.7,
            "story": 4.8,
            "grammar": 4.7,
            "character": 4.7,
        },
        "stats": {"ratings": ratings},
    }


def _reviews_payload(reviews):
    return {"id": 21220, "sort": "top", "page": 1, "reviews": reviews}


def _review(review_id, text="Great read.", url=None):
    return {
        "id": review_id,
        "title": "Nice",
        "author": {"name": "reader"},
        "date": "2024-01-01T00:00:00Z",
        "scores": {"overall": 5},
        "text": text,
        "url": url or f"https://www.royalroad.com/fiction/21220?review={review_id}",
    }


@pytest.fixture(autouse=True)
def _reset_state(monkeypatch, tmp_path):
    rrs.clear_cache()
    monkeypatch.setattr(rrs.settings, "royalroad_evidence_enabled", True)
    monkeypatch.setattr(rrs.settings, "royalroad_api_key", "test-key")
    monkeypatch.setattr(
        rrs.settings, "royalroad_evidence_base_url", "https://api.api.sh"
    )
    monkeypatch.setattr(
        rrs.settings, "royalroad_credit_ledger_path", str(tmp_path / "ledger.json")
    )
    monkeypatch.setattr(rrs.settings, "royalroad_monthly_credit_limit", 1000)
    yield
    rrs.clear_cache()


def _install_get(monkeypatch, calls, handler):
    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append({"url": url, "params": params, "timeout": timeout})
        return handler(url, params)

    monkeypatch.setattr(rrs.requests, "get", fake_get)


def _route(fiction=None, reviews=None):
    def handler(url, params):
        if "/fiction" in url:
            return FakeResponse(fiction if fiction is not None else {})
        return FakeResponse(reviews if reviews is not None else {})

    return handler


# 1. Valid fiction rating mapping
def test_valid_fiction_rating_mapping(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(fiction=_fiction_payload(overall=4.8, ratings=17749), reviews=_reviews_payload([])),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert len(evidence.ratings) == 1
    rating = evidence.ratings[0]
    assert rating.source == "royalroad"
    assert rating.average_rating == 4.8
    assert rating.rating_count == 17749
    assert rating.rating_scale == 5
    assert rating.reference_url == "https://www.royalroad.com/fiction/21220"


# 2. Valid review mapping
def test_valid_review_mapping(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(
            fiction=_fiction_payload(),
            reviews=_reviews_payload([_review(1965919, "Loved it.")]),
        ),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert len(evidence.reviews) == 1
    review = evidence.reviews[0]
    assert review.review_id == "1965919"
    assert review.source == "royalroad"
    assert review.text == "Loved it."
    assert review.reference_url.endswith("review=1965919")


# 3. Multiple reviews
def test_multiple_reviews(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(
            fiction=_fiction_payload(),
            reviews=_reviews_payload([_review(1, "a"), _review(2, "b"), _review(3, "c")]),
        ),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert [r.review_id for r in evidence.reviews] == ["1", "2", "3"]


# 4. Missing rating data
def test_missing_rating_data(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(fiction={"id": 21220, "url": "x"}, reviews=_reviews_payload([])),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == []


# 5. Empty review list
def test_empty_review_list(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(fiction=_fiction_payload(), reviews=_reviews_payload([])),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.reviews == []
    assert len(evidence.ratings) == 1


# 6. Invalid fiction ID -> no request, empty evidence
def test_invalid_fiction_id(monkeypatch):
    calls = []
    _install_get(monkeypatch, calls, _route())

    evidence = rrs.fetch_candidate_evidence(_book(external_id="not-a-number"))

    assert evidence.ratings == [] and evidence.reviews == []
    assert calls == []


# 7. Non-Royal-Road book -> no request, empty evidence
def test_non_royalroad_book(monkeypatch):
    calls = []
    _install_get(monkeypatch, calls, _route())

    evidence = rrs.fetch_candidate_evidence(_book(source="manual"))

    assert evidence.ratings == [] and evidence.reviews == []
    assert calls == []


# 8. Feature disabled -> no request
def test_feature_disabled(monkeypatch):
    monkeypatch.setattr(rrs.settings, "royalroad_evidence_enabled", False)
    calls = []
    _install_get(monkeypatch, calls, _route())

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []
    assert calls == []


# 9. Missing API key -> no request
def test_missing_api_key(monkeypatch):
    monkeypatch.setattr(rrs.settings, "royalroad_api_key", "   ")
    calls = []
    _install_get(monkeypatch, calls, _route())

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []
    assert calls == []


# 10. HTTP error -> empty evidence, no crash
def test_http_error(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        lambda url, params: FakeResponse({}, status_code=500),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []


# 11. Timeout -> empty evidence, no crash
def test_timeout(monkeypatch):
    calls = []

    def handler(url, params):
        raise requests.Timeout("slow")

    _install_get(monkeypatch, calls, handler)

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []


# 12. Malformed JSON / structure -> empty evidence
def test_malformed_structure(monkeypatch):
    calls = []
    # json() returns a list, not the expected object shape.
    _install_get(
        monkeypatch,
        calls,
        lambda url, params: FakeResponse([1, 2, 3]),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []


# 13. Review text exceeding maximum length is truncated safely
def test_review_text_exceeding_max_length(monkeypatch):
    calls = []
    long_text = "x" * 12000
    _install_get(
        monkeypatch,
        calls,
        _route(fiction=_fiction_payload(), reviews=_reviews_payload([_review(1, long_text)])),
    )

    evidence = rrs.fetch_candidate_evidence(_book())

    assert len(evidence.reviews) == 1
    assert len(evidence.reviews[0].text) == 10000


# 14. 24-hour cache behavior (no refresh within TTL, refresh after expiry)
def test_cache_ttl(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(fiction=_fiction_payload(), reviews=_reviews_payload([_review(1)])),
    )

    first = rrs.fetch_candidate_evidence(_book())
    assert len(calls) == 2

    # Within TTL: served from cache, no new requests.
    second = rrs.fetch_candidate_evidence(_book())
    assert second is first
    assert len(calls) == 2

    # Simulate 25 hours later: cache expired, a fresh fetch occurs.
    real_monotonic = rrs.time.monotonic
    monkeypatch.setattr(rrs.time, "monotonic", lambda: real_monotonic() + 25 * 3600)
    rrs.fetch_candidate_evidence(_book())
    assert len(calls) == 4


# 15. Empty-result caching prevents repeat requests
def test_empty_result_is_cached(monkeypatch):
    calls = []
    _install_get(monkeypatch, calls, _route(fiction={"id": 21220}, reviews=_reviews_payload([])))

    first = rrs.fetch_candidate_evidence(_book())
    second = rrs.fetch_candidate_evidence(_book())

    assert first.ratings == [] and first.reviews == []
    assert len(calls) == 2  # only the first (uncached) candidate fetched


# 16. No repeated requests for cached candidates
def test_no_repeated_requests_for_cached_candidate(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(fiction=_fiction_payload(), reviews=_reviews_payload([_review(1)])),
    )

    rrs.fetch_candidate_evidence(_book())
    rrs.fetch_candidate_evidence(_book())
    rrs.fetch_candidate_evidence(_book())

    assert len(calls) == 2


# 17. No more than two requests per uncached candidate
def test_at_most_two_requests_per_uncached_candidate(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(fiction=_fiction_payload(), reviews=_reviews_payload([_review(1)])),
    )

    rrs.fetch_candidate_evidence(_book())

    assert len(calls) == 2
    assert sum("/fiction" in c["url"] for c in calls) == 1
    assert sum("/reviews" in c["url"] for c in calls) == 1
    # Finite timeout is always set.
    assert all(c["timeout"] for c in calls)


# 18. Evidence provider integration with search_with_agents (full endpoint path)
def test_search_with_agents_uses_royalroad_evidence(client, auth_headers, monkeypatch):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service
    from backend.services.agentic_discovery_service import ExtractedPreferences

    rrs.clear_cache()
    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    # Royal Road evidence enabled + key configured (shared settings object).
    monkeypatch.setattr(rrs.settings, "royalroad_evidence_enabled", True)
    monkeypatch.setattr(rrs.settings, "royalroad_api_key", "test-key")

    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(
            fiction=_fiction_payload(overall=4.9, ratings=5000),
            reviews=_reviews_payload([_review(111, "Excellent progression.")]),
        ),
    )

    assert client.put(
        "/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]}
    ).status_code == 200

    created = client.post(
        "/books/",
        headers=auth_headers,
        json={
            "title": "Mother of Learning",
            "description": "A time-loop academy fantasy.",
            "source": "royalroad",
            "external_id": FICTION_ID,
        },
    )
    assert created.status_code == 201, created.text
    candidate_id = created.json()["id"]

    class FakeIndex:
        def sync_books(self, books):
            pass

        def search(self, query, eligible_ids, limit):
            return {book_id: 0.9 for book_id in eligible_ids}

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return ExtractedPreferences(), list(retrieval), retrieval

    captured = {}

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["candidates"] = candidates
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: FakeIndex())
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [])
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "time loop academy fantasy", "limit": 4},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "agentic"
    # The evaluation crew received genuine Royal Road evidence.
    assert candidate_id in [c.book_id for c in captured["candidates"]]
    enriched = next(c for c in captured["candidates"] if c.book_id == candidate_id)
    assert enriched.source_evidence.ratings[0].average_rating == 4.9
    assert enriched.source_evidence.reviews[0].review_id == "111"
    # Evidence was actually fetched from the (mocked) provider.
    assert len(calls) == 2


# 19. Evaluation output reports available/unavailable evidence correctly
def test_evaluation_reports_available_and_unavailable_evidence(monkeypatch):
    calls = []
    _install_get(
        monkeypatch,
        calls,
        _route(
            fiction=_fiction_payload(overall=4.5, ratings=200),
            reviews=_reviews_payload([_review(1, "a"), _review(2, "b")]),
        ),
    )
    evidence = rrs.fetch_candidate_evidence(_book())
    book = SimpleNamespace(
        id=1,
        title="T",
        author="A",
        description="D",
        genres=[],
        themes=[],
        tags=[],
        tone=None,
        pacing=None,
        length_category=None,
        source="royalroad",
        external_id=FICTION_ID,
    )
    candidate = build_evaluation_input(book, evidence)
    output = CandidateEvaluationOutput(
        book_id=1,
        suitability="strong",
        rating_evidence_ids=[0],
        review_evidence_ids=["1", "2"],
        recurring_review_findings=[],
    )
    evaluation = build_suitability_evaluation(candidate, output)
    assert evaluation.rating_evidence_status == "available"
    assert evaluation.review_evidence_status == "available"

    # Empty evidence must be reported as unavailable.
    empty_candidate = build_evaluation_input(book, CandidateEvaluationEvidence())
    empty_output = CandidateEvaluationOutput(book_id=1, suitability="insufficient evidence")
    empty_evaluation = build_suitability_evaluation(empty_candidate, empty_output)
    assert empty_evaluation.rating_evidence_status == "unavailable"
    assert empty_evaluation.review_evidence_status == "unavailable"


# Extra: disabled integration makes no request even via the default provider path
def test_default_provider_none_when_disabled(monkeypatch):
    import backend.services.agentic_discovery_service as agentic_service

    monkeypatch.setattr(rrs.settings, "royalroad_evidence_enabled", False)
    assert agentic_service._default_evidence_provider() is None

    monkeypatch.setattr(rrs.settings, "royalroad_evidence_enabled", True)
    monkeypatch.setattr(rrs.settings, "royalroad_api_key", "")
    assert agentic_service._default_evidence_provider() is None

    monkeypatch.setattr(rrs.settings, "royalroad_api_key", "key")
    assert agentic_service._default_evidence_provider() is rrs.fetch_candidate_evidence