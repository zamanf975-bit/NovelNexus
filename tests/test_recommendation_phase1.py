"""Phase 1 regression tests: query-stated hard exclusions through the real path.

These exercise POST /recommendations/search (and search_with_agents for the
external-only case) with natural-language queries, rather than pre-structured
preferences: extraction -> merging -> filtering -> scoring -> selection.
"""

import pytest

from backend.services.agentic_discovery_service import (
    ExtractedPreferences,
    keep_explicit_query_preferences,
)
from backend.services.external_book_source import ExternalCandidate
from backend.services.query_preferences import extract_query_exclusions


def _make_book(client, headers, title, description, *, genres=None, tags=None):
    payload = {
        "title": title,
        "description": description,
        "source": "manual",
        "genres": list(genres or []),
        "tags": list(tags or []),
    }
    response = client.post("/books/", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _set_profile(client, headers):
    response = client.put(
        "/profile/", headers=headers, json={"preferred_genres": ["Fantasy"]}
    )
    assert response.status_code == 200, response.text


def _result_ids(payload):
    return [item["book"]["id"] for item in payload["recommendations"]]


def _disable_ai_modes(monkeypatch):
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", False)
    monkeypatch.setattr(
        semantic_service.settings, "semantic_recommendations_enabled", False
    )


# ---------------------------------------------------------------------------
# Deterministic fallback (both AI modes off)
# ---------------------------------------------------------------------------

def test_extract_query_exclusions_required_expressions():
    assert extract_query_exclusions("Exclude cultivation and harem.") == [
        "cultivation",
        "harem",
    ]
    assert extract_query_exclusions("No cultivation.") == ["cultivation"]
    assert extract_query_exclusions("I don't want xianxia.") == ["xianxia"]
    assert extract_query_exclusions("Avoid female protagonists.") == [
        "female protagonist"
    ]
    assert extract_query_exclusions("Male protagonist only.") == [
        "female protagonist"
    ]
    assert extract_query_exclusions("Harem-free fantasy.") == ["harem"]
    # Negation syntax is an exclusion, never a positive requirement.
    assert extract_query_exclusions("cultivation-free progression fantasy") == [
        "cultivation"
    ]
    # No exclusion verbs -> no exclusions.
    assert extract_query_exclusions("hopeful fantasy with found family") == []
    # Generic nouns after a verb are not content terms.
    assert extract_query_exclusions("exclude books with overly long arcs") == []


def test_keep_explicit_normalizes_llm_avoid_values():
    query = "Exclude cultivation and avoid harem in fantasy novels"
    extracted = ExtractedPreferences(
        content_to_avoid=["exclude cultivation", "avoid harem"]
    )
    accepted = keep_explicit_query_preferences(query, extracted)
    assert accepted.content_to_avoid == ["cultivation", "harem"]


def test_deterministic_fallback_enforces_query_exclusions(
    client, auth_headers, monkeypatch
):
    _disable_ai_modes(monkeypatch)
    _set_profile(client, auth_headers)
    cultivation_id = _make_book(
        client,
        auth_headers,
        "Cultivation Path",
        "A fantasy novel about cultivation realms and sects.",
        genres=["Fantasy"],
    )
    eligible_id = _make_book(
        client,
        auth_headers,
        "Dragon Mystery",
        "A fantasy mystery novel about a dragon and a clever thief.",
        genres=["Fantasy"],
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={
            "query": "fantasy novels with mysteries. Exclude cultivation and harem.",
            "limit": 5,
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "deterministic_fallback"
    assert _result_ids(payload) == [eligible_id]
    assert cultivation_id not in _result_ids(payload)


def test_deterministic_fallback_male_protagonist_only(
    client, auth_headers, monkeypatch
):
    _disable_ai_modes(monkeypatch)
    _set_profile(client, auth_headers)
    female_id = _make_book(
        client,
        auth_headers,
        "Her Journey",
        "A fantasy adventure led by a female protagonist.",
        genres=["Fantasy"],
    )
    male_id = _make_book(
        client,
        auth_headers,
        "His Journey",
        "A fantasy adventure led by a male protagonist.",
        genres=["Fantasy"],
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "male protagonist only fantasy adventure", "limit": 5},
    )

    assert response.status_code == 200, response.text
    assert _result_ids(response.json()) == [male_id]
    assert female_id not in _result_ids(response.json())


def test_deterministic_fallback_harem_free_and_dont_want_xianxia(
    client, auth_headers, monkeypatch
):
    _disable_ai_modes(monkeypatch)
    _set_profile(client, auth_headers)
    harem_id = _make_book(
        client,
        auth_headers,
        "Harem Academy",
        "A fantasy academy story.",
        genres=["Fantasy"],
        tags=["Harem"],
    )
    xianxia_id = _make_book(
        client,
        auth_headers,
        "Sect Disciple",
        "A martial advancement fantasy.",
        genres=["Fantasy"],
        tags=["Xianxia"],
    )
    eligible_id = _make_book(
        client,
        auth_headers,
        "Clean Fantasy",
        "A hopeful fantasy adventure about friendship.",
        genres=["Fantasy"],
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={
            "query": "harem-free fantasy novels, I don't want xianxia",
            "limit": 5,
        },
    )

    assert response.status_code == 200, response.text
    ids = _result_ids(response.json())
    assert ids == [eligible_id]
    assert harem_id not in ids and xianxia_id not in ids


def test_deterministic_fallback_no_eligible_results(
    client, auth_headers, monkeypatch
):
    _disable_ai_modes(monkeypatch)
    _set_profile(client, auth_headers)
    _make_book(
        client,
        auth_headers,
        "Only Cultivation",
        "A fantasy novel entirely about cultivation.",
        genres=["Fantasy"],
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy novels. Exclude cultivation.", "limit": 5},
    )

    assert response.status_code == 200, response.text
    assert response.json()["recommendations"] == []


# ---------------------------------------------------------------------------
# Semantic (hybrid) mode
# ---------------------------------------------------------------------------

class _AllSimilarEmbedder:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


def test_semantic_search_enforces_query_exclusions(
    client, auth_headers, monkeypatch
):
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", False)
    monkeypatch.setattr(
        semantic_service.settings, "semantic_recommendations_enabled", True
    )
    monkeypatch.setattr(
        semantic_service, "get_embedding_provider", lambda: _AllSimilarEmbedder()
    )
    _set_profile(client, auth_headers)
    cultivation_id = _make_book(
        client,
        auth_headers,
        "Dragon Cultivation Path",
        "A dragon fantasy novel about cultivation realms.",
        genres=["Fantasy"],
    )
    eligible_id = _make_book(
        client,
        auth_headers,
        "Dragon Mystery",
        "A dragon fantasy mystery novel about a clever thief.",
        genres=["Fantasy"],
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={
            "query": "dragon fantasy novels with a mystery. Exclude cultivation.",
            "limit": 5,
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "semantic"
    assert _result_ids(payload) == [eligible_id]
    assert cultivation_id not in _result_ids(payload)


# ---------------------------------------------------------------------------
# Agentic-failure fallback
# ---------------------------------------------------------------------------

def test_agentic_failure_fallback_enforces_query_exclusions(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(
        semantic_service.settings, "semantic_recommendations_enabled", False
    )

    def _boom(*args, **kwargs):
        raise RuntimeError("synthetic agent failure")

    monkeypatch.setattr(agentic_service, "search_with_agents", _boom)
    _set_profile(client, auth_headers)
    cultivation_id = _make_book(
        client,
        auth_headers,
        "Cultivation Path",
        "A fantasy novel about cultivation realms and sects.",
        genres=["Fantasy"],
    )
    eligible_id = _make_book(
        client,
        auth_headers,
        "Dragon Mystery",
        "A fantasy mystery novel about a dragon and a clever thief.",
        genres=["Fantasy"],
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={
            "query": "fantasy novels with mysteries. Exclude cultivation.",
            "limit": 5,
        },
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "deterministic_fallback"
    assert _result_ids(payload) == [eligible_id]
    assert cultivation_id not in _result_ids(payload)


# ---------------------------------------------------------------------------
# External-only agentic discovery (empty local catalog, B1)
# ---------------------------------------------------------------------------

def _external_candidate(candidate_id, title, **overrides):
    fields = {
        "candidate_id": candidate_id,
        "title": title,
        "author": "Test Author",
        "description": "A fantasy progression novel about a dragon rider who solves mysteries.",
        "cover_url": None,
        "source": "openlibrary",
        "external_id": candidate_id.split(":")[-1],
        "source_url": f"https://openlibrary.org/works/{candidate_id.split(':')[-1]}",
        "genres": ["Fantasy"],
        "tags": ["progression"],
        "metadata_available": True,
    }
    fields.update(overrides)
    return ExternalCandidate(**fields)


def _external_ids(payload):
    ids = []
    for item in payload["recommendations"]:
        external = item.get("external_book")
        ids.append(external["candidate_id"] if external else item["book"]["id"])
    return ids


def _run_external_only(client, auth_headers, monkeypatch, candidates, query):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service
    from backend.schemas.evaluation import CandidateEvaluationOutput

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(
        semantic_service.settings, "semantic_recommendations_enabled", False
    )
    monkeypatch.setattr(agentic_service.settings, "tavily_enabled", False)
    monkeypatch.setattr(agentic_service.settings, "web_discovery_enabled", False)
    _set_profile(client, auth_headers)

    class _Provider:
        def embed(self, texts):
            return [[1.0, 0.0] for _ in texts]

    captured = {"ids": [], "preferences": None}

    def fake_evaluation(crew_query, preferences, crew_candidates, ranked):
        captured["ids"] = [c.book_id for c in crew_candidates]
        captured["preferences"] = dict(preferences)
        evaluations = {
            c.book_id: CandidateEvaluationOutput(
                book_id=c.book_id, suitability="strong"
            )
            for c in crew_candidates
        }
        rationales = {c.book_id: "Fits the request." for c in crew_candidates}
        return evaluations, rationales, [c.book_id for c in crew_candidates]

    monkeypatch.setattr(
        agentic_service, "external_search", lambda *a, **k: candidates
    )
    monkeypatch.setattr(agentic_service, "get_embedding_provider", lambda: _Provider())
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )
    # Crew 1 must not be required: with an empty local pool it never runs, and
    # query exclusions must still reach external filtering (B1).
    monkeypatch.setattr(
        agentic_service,
        "run_discovery_crew",
        lambda *a, **k: pytest.fail("Crew 1 ran despite empty local pool"),
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": query, "limit": 5},
    )
    assert response.status_code == 200, response.text
    return response.json(), captured


def test_external_only_discovery_applies_query_exclusions(
    client, auth_headers, monkeypatch
):
    cultivation = _external_candidate(
        "openlibrary:OLCULT",
        "Sect Path",
        description="A cultivation progression fantasy about sect advancement and realms.",
        tags=["cultivation", "progression"],
    )
    eligible = _external_candidate("openlibrary:OLELIG", "Dragon Mystery")
    payload, captured = _run_external_only(
        client,
        auth_headers,
        monkeypatch,
        [cultivation, eligible],
        "fantasy progression novels with mysteries. Exclude cultivation and harem.",
    )

    returned_ids = _external_ids(payload)
    assert returned_ids == ["openlibrary:OLELIG"]
    assert "openlibrary:OLCULT" not in captured["ids"]
    # The structured preferences actually seen downstream carry the exclusion.
    downstream_prefs = captured["preferences"]["reading_preferences"]
    assert "cultivation" in downstream_prefs["content_to_avoid"]
    assert "harem" in downstream_prefs["content_to_avoid"]


def test_external_exclusion_in_extracted_content_only(
    client, auth_headers, monkeypatch
):
    sneaky = _external_candidate(
        "openlibrary:OLSNEAK",
        "Clean-Sounding Tale",
        description="A fantasy progression novel about a dragon rider who climbs.",
        extracted_content=(
            "Full text: the hero begins cultivation of inner energy in a sect "
            "and breaks through realms over many chapters."
        ),
    )
    eligible = _external_candidate("openlibrary:OLELIG", "Dragon Mystery")
    payload, captured = _run_external_only(
        client,
        auth_headers,
        monkeypatch,
        [sneaky, eligible],
        "fantasy progression novels. Exclude cultivation.",
    )

    returned_ids = _external_ids(payload)
    assert returned_ids == ["openlibrary:OLELIG"]
    assert "openlibrary:OLSNEAK" not in captured["ids"]


def test_external_exclusion_in_title_and_insufficient_evidence(
    client, auth_headers, monkeypatch
):
    titled = _external_candidate(
        "openlibrary:OLTITLE",
        "Harem Academy Chronicles",
        description="A fantasy progression novel about a dragon rider who climbs.",
    )
    unevidenced = _external_candidate(
        "openlibrary:OLEVID",
        "Mystery Book",
        description=None,
        extracted_content="Some extracted text with no synopsis.",
    )
    eligible = _external_candidate("openlibrary:OLELIG", "Dragon Mystery")
    payload, captured = _run_external_only(
        client,
        auth_headers,
        monkeypatch,
        [titled, unevidenced, eligible],
        "fantasy progression novels. Exclude harem.",
    )

    returned_ids = _external_ids(payload)
    assert returned_ids == ["openlibrary:OLELIG"]
    assert "openlibrary:OLTITLE" not in captured["ids"]
    assert "openlibrary:OLEVID" not in captured["ids"]


# ---------------------------------------------------------------------------
# Tavily provenance (B6)
# ---------------------------------------------------------------------------

def test_tavily_candidate_genres_not_fabricated_from_preferences():
    from backend.services.agentic_discovery_service import _build_tavily_candidate

    search_result = {
        "url": "https://royalroad.com/fiction/999/test",
        "title": "Test Novel",
        "content": "A student with a progression system levels up in a fantasy world.",
        "score": 0.9,
    }
    candidate = _build_tavily_candidate(
        search_result, None, ["Fantasy", "Romance"], {"content_to_avoid": []}
    )
    assert candidate is not None
    # User preferences must not be copied onto the candidate as evidence.
    assert candidate.genres == []
