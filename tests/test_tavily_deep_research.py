"""Offline tests for Tavily deep research pipeline (no live API calls).

All Tavily HTTP calls are monkeypatched with fake responses. Exa is not tested
here — it has been removed from the architecture.
"""

import json
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

# Ensure backend services can be imported
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))

from backend.services.agentic_discovery_service import (
    _build_tavily_candidate,
    _build_tavily_queries,
    _domain,
    _short,
)
from backend.services.external_book_source import ExternalCandidate
from backend.services.recommendation_scoring import (
    EXTERNAL_CATEGORY_WEIGHTS,
    score_external_candidate,
)
from backend.services.web_discovery_service import (
    _TavilyBudget,
    _tavily_extract,
    _tavily_search,
)


# ---------------------------------------------------------------------------
# Fake HTTP response helpers
# ---------------------------------------------------------------------------

class _FakeTavilyResponse:
    def __init__(self, status_code, json_payload=None, raise_on_json=False):
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._json_payload = json_payload or {}
        self._raise_on_json = raise_on_json

    def json(self):
        if self._raise_on_json:
            raise ValueError("not valid JSON")
        return self._json_payload


def _fake_post_search(url, json=None, timeout=None):
    """Fake requests.post for Tavily search."""
    query = json.get("query", "")
    depth = json.get("search_depth", "basic")
    if "error" in query.casefold():
        return _FakeTavilyResponse(500, {"error": "server error"})
    if "quota" in query.casefold():
        return _FakeTavilyResponse(402, {"error": "insufficient credits"})
    if "unauthorized" in query.casefold():
        return _FakeTavilyResponse(401, {"error": "unauthorized"})
    return _FakeTavilyResponse(
        200,
        {
            "results": [
                {
                    "url": "https://royalroad.com/fiction/12345/test-novel",
                    "title": "Test Novel",
                    "content": "A student discovers they can steal abilities permanently by touch.",
                    "score": 0.95,
                },
                {
                    "url": "https://novelupdates.com/series/another-novel",
                    "title": "Another Novel",
                    "content": "A temporary power absorber who copies skills for one chapter.",
                    "score": 0.80,
                },
            ]
        },
    )


def _fake_post_extract(url, json=None, timeout=None):
    """Fake requests.post for Tavily extract."""
    urls = json.get("urls", [])
    results = []
    for u in urls:
        if "blocked" in u:
            results.append({"url": u, "raw_content": "", "title": ""})
        else:
            results.append(
                {
                    "url": u,
                    "title": "Extracted Title",
                    "raw_content": (
                        "By Jane Author. A student discovers they can steal abilities "
                        "permanently by touch. The protagonist is Marcus, a reluctant "
                        "hero who grows through a litrpg system with levels and ranks. "
                        "The story is ongoing and updates weekly. Genres: fantasy, "
                        "progression, litrpg. Themes: found family, revenge."
                    ),
                }
            )
    return _FakeTavilyResponse(200, {"results": results})


# ---------------------------------------------------------------------------
# _build_tavily_queries tests
# ---------------------------------------------------------------------------

def test_build_tavily_queries_generates_domain_specific_queries():
    extracted = SimpleNamespace()
    prefs = {"content_to_avoid": ["gore"]}
    queries = _build_tavily_queries("fantasy academy", extracted, ["Fantasy"], prefs)
    assert len(queries) >= 2
    assert any("royalroad.com" in q for q in queries)
    assert any("fantasy" in q.casefold() for q in queries)
    # No duplicate queries
    assert len(queries) == len(set(q.casefold() for q in queries))


def test_build_tavily_queries_no_preferences_returns_fallback():
    extracted = SimpleNamespace()
    queries = _build_tavily_queries("", extracted, [], {})
    assert len(queries) >= 1
    assert any("novel" in q.casefold() for q in queries)


# ---------------------------------------------------------------------------
# _tavily_search tests (mocked)
# ---------------------------------------------------------------------------

@patch("backend.services.web_discovery_service.requests.post", side_effect=_fake_post_search)
def test_tavily_search_returns_structured_results(mock_post):
    from backend.services.web_discovery_service import settings
    # Enable Tavily for this test
    settings.tavily_enabled = True
    settings.tavily_api_key = "test-key"
    settings.tavily_basic_searches_per_request = 4
    settings.tavily_advanced_searches_per_request = 2
    settings.tavily_extracts_per_request = 8
    settings.tavily_cache_ttl_seconds = 3600

    try:
        budget = _TavilyBudget(settings)
        results = _tavily_search(
            ["fantasy novel", "litrpg progression"],
            budget,
            timeout=10,
            search_depth="basic",
        )
        assert len(results) > 0
        for r in results:
            assert "url" in r
            assert "title" in r
            assert "content" in r
            assert "score" in r
            assert r["search_depth"] in ("basic", "advanced")
    finally:
        settings.tavily_enabled = False


@patch("backend.services.web_discovery_service.requests.post", side_effect=_fake_post_search)
def test_tavily_search_budget_exhaustion(mock_post):
    from backend.services.web_discovery_service import settings
    settings.tavily_enabled = True
    settings.tavily_api_key = "test-key"
    settings.tavily_basic_searches_per_request = 0  # No budget
    settings.tavily_advanced_searches_per_request = 0
    settings.tavily_extracts_per_request = 0

    try:
        budget = _TavilyBudget(settings)
        results = _tavily_search(
            ["fantasy novel"], budget, timeout=10, search_depth="basic"
        )
        assert results == []  # Budget exhausted
    finally:
        settings.tavily_enabled = False


@patch("backend.services.web_discovery_service.requests.post", side_effect=_fake_post_search)
def test_tavily_search_handles_quota_error(mock_post):
    from backend.services.web_discovery_service import settings
    settings.tavily_enabled = True
    settings.tavily_api_key = "test-key"
    settings.tavily_basic_searches_per_request = 4
    settings.tavily_advanced_searches_per_request = 2

    try:
        budget = _TavilyBudget(settings)
        results = _tavily_search(
            ["quota exhausted query"], budget, timeout=10, search_depth="basic"
        )
        assert results == []  # Quota error handled gracefully
    finally:
        settings.tavily_enabled = False


# ---------------------------------------------------------------------------
# _tavily_extract tests (mocked)
# ---------------------------------------------------------------------------

@patch("backend.services.web_discovery_service.requests.post", side_effect=_fake_post_extract)
def test_tavily_extract_returns_content(mock_post):
    from backend.services.web_discovery_service import settings
    settings.tavily_enabled = True
    settings.tavily_api_key = "test-key"
    settings.tavily_extracts_per_request = 8

    try:
        budget = _TavilyBudget(settings)
        results = _tavily_extract(
            ["https://royalroad.com/fiction/12345/test-novel"],
            budget,
            timeout=10,
        )
        assert "https://royalroad.com/fiction/12345/test-novel" in results
        entry = results["https://royalroad.com/fiction/12345/test-novel"]
        assert "raw_content" in entry
        assert "Marcus" in entry["raw_content"]
        assert "litrpg" in entry["raw_content"].casefold()
    finally:
        settings.tavily_enabled = False


# ---------------------------------------------------------------------------
# _build_tavily_candidate tests
# ---------------------------------------------------------------------------

def test_build_tavily_candidate_extracts_structured_evidence():
    search_result = {
        "url": "https://royalroad.com/fiction/12345/test-novel",
        "title": "Test Novel",
        "content": "A student discovers they can steal abilities permanently by touch.",
        "score": 0.95,
    }
    extracted_page = {
        "url": "https://royalroad.com/fiction/12345/test-novel",
        "title": "Test Novel",
        "raw_content": (
            "By Jane Author. A student discovers they can steal abilities permanently "
            "by touch. The protagonist is Marcus, a reluctant hero who grows through "
            "a litrpg system with levels and ranks. The story is ongoing."
        ),
    }
    candidate = _build_tavily_candidate(
        search_result, extracted_page, ["Fantasy"], {"content_to_avoid": []}
    )
    assert candidate is not None
    assert candidate.title == "Test Novel"
    assert candidate.author == "Jane Author"
    assert "Marcus" in (candidate.protagonist or "")
    assert candidate.confidence_level == "medium"
    assert candidate.verification_status == "partially_verified"
    assert "https://royalroad.com/fiction/12345/test-novel" in candidate.evidence_urls
    assert candidate.discovery_provider == "tavily"
    # Permanent ability theft detected
    assert "ability_theft" in candidate.tags


def test_build_tavily_candidate_temporary_absorption_not_permanent():
    search_result = {
        "url": "https://scribblehub.com/series/absorber",
        "title": "Temporary Absorber",
        "content": "A temporary power absorber who copies skills for one chapter.",
        "score": 0.80,
    }
    extracted_page = None
    candidate = _build_tavily_candidate(
        search_result, extracted_page, ["Fantasy"], {"content_to_avoid": []}
    )
    assert candidate is not None
    assert "ability_absorption" in candidate.tags or "ability_copying" in candidate.tags


def test_build_tavily_candidate_rejects_missing_title():
    search_result = {"url": "https://example.com/no-title", "title": "", "content": ""}
    candidate = _build_tavily_candidate(
        search_result, None, ["Fantasy"], {"content_to_avoid": []}
    )
    assert candidate is None


# ---------------------------------------------------------------------------
# score_external_candidate tests
# ---------------------------------------------------------------------------

def _make_candidate(**overrides):
    base = SimpleNamespace(
        title="Test Novel",
        author="Jane Author",
        premise="A student discovers they can steal abilities permanently by touch.",
        description=None,
        protagonist="Marcus",
        genres=["Fantasy", "Progression"],
        tags=["ability_theft", "litrpg"],
        publication_info="ongoing",
        extracted_content="Full page content about Marcus and his litrpg journey.",
    )
    base.__dict__.update(overrides)
    return base


def test_score_external_candidate_premise_mechanic_match():
    candidate = _make_candidate()
    score = score_external_candidate(
        candidate, ["Fantasy"], {"content_to_avoid": []}
    )
    assert score.score > 0
    assert score.matching_genres == ("Fantasy",)


def test_score_external_candidate_protagonist_match():
    candidate = _make_candidate()
    score = score_external_candidate(
        candidate, ["Fantasy"], {"content_to_avoid": [], "preferred_tones": ["reluctant"]}
    )
    assert score.score > 0


def test_score_external_candidate_hard_constraint_rejection():
    candidate = _make_candidate()
    # "gore" matches avoided content in premise/tags
    score = score_external_candidate(
        candidate, ["Fantasy"], {"content_to_avoid": ["gore"]}
    )
    # "gore" is not in the candidate, so it should pass
    assert score.score > 0

    # Add "gore" to premise
    candidate.premise = "A story with gore and violence."
    score = score_external_candidate(
        candidate, ["Fantasy"], {"content_to_avoid": ["gore"]}
    )
    assert score.score == 0.0
    assert "gore" in score.avoided_matches


def test_score_external_candidate_weights_sum_to_one():
    total = sum(EXTERNAL_CATEGORY_WEIGHTS.values())
    assert abs(total - 1.0) < 0.001


def test_score_external_candidate_insufficient_evidence_low_score():
    candidate = SimpleNamespace(
        title="Mystery Book",
        author=None,
        premise=None,
        description=None,
        protagonist=None,
        genres=[],
        tags=[],
        publication_info=None,
        extracted_content="",
    )
    score = score_external_candidate(candidate, [], {"content_to_avoid": []})
    assert score.score == 0.0


# ---------------------------------------------------------------------------
# _domain / _short helper tests
# ---------------------------------------------------------------------------

def test_domain_extraction():
    d = _domain("https://royalroad.com/fiction/12345")
    assert d == "royalroad.com" or d == "www.royalroad.com"
    d2 = _domain("https://www.novelupdates.com/series/abc")
    assert "novelupdates.com" in d2


def test_short_url_hashing():
    s1 = _short("https://royalroad.com/fiction/12345/test-novel")
    s2 = _short("https://royalroad.com/fiction/12345/test-novel")
    assert s1 == s2  # Deterministic
    assert len(s1) <= 24  # Default bounded length


# ---------------------------------------------------------------------------
# ExternalCandidate structured evidence fields
# ---------------------------------------------------------------------------

def test_external_candidate_has_deep_research_fields():
    c = ExternalCandidate(
        candidate_id="tavily:abc123:def456",
        title="Test Novel",
        author="Jane Author",
        description="A premise.",
        cover_url=None,
        source="tavily",
        external_id="tavily:abc123",
        source_url="https://royalroad.com/fiction/12345",
        genres=["Fantasy"],
        tags=["ability_theft"],
        metadata_available=True,
        source_domain="royalroad.com",
        discovery_provider="tavily",
        metadata_provenance="tavily_search_extract",
        source_urls=["https://royalroad.com/fiction/12345"],
        review_snippets=[],
        extracted_content="Full content here.",
        premise="A premise about Marcus.",
        protagonist="Marcus",
        publication_info="ongoing",
        evidence_urls=["https://royalroad.com/fiction/12345"],
        confidence_level="medium",
        verification_status="partially_verified",
    )
    assert c.extracted_content == "Full content here."
    assert c.premise == "A premise about Marcus."
    assert c.protagonist == "Marcus"
    assert c.publication_info == "ongoing"
    assert c.confidence_level == "medium"
    assert c.verification_status == "partially_verified"
    assert c.evidence_urls == ["https://royalroad.com/fiction/12345"]


# ---------------------------------------------------------------------------
# ExternalCandidate defaults preserved (backwards compat)
# ---------------------------------------------------------------------------

def test_external_candidate_defaults_preserved():
    c = ExternalCandidate(
        candidate_id="openlibrary:OL1W",
        title="Open Library Book",
        author="Author",
        description=None,
        cover_url=None,
        source="openlibrary",
        external_id="OL1W",
        source_url="https://openlibrary.org/works/OL1W",
        genres=[],
        tags=[],
        metadata_available=False,
    )
    assert c.extracted_content is None
    assert c.premise is None
    assert c.protagonist is None
    assert c.publication_info is None
    assert c.evidence_urls == []
    assert c.confidence_level == "low"
    assert c.verification_status == "unverified"
