import logging

import pytest

from backend.schemas.evaluation import (
    CandidateEvaluationEvidence,
    CandidateEvaluationOutput,
)
from backend.services.external_book_source import ExternalCandidate


class _FakeProvider:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


class _FakeIndex:
    def sync_books(self, books):
        pass

    def search(self, query, eligible_ids, limit):
        return {book_id: 0.9 for book_id in eligible_ids}


def test_external_candidate_reaches_crew2_and_response(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)

    assert client.put(
        "/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]}
    ).status_code == 200
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Local Fantasy", "description": "A local fantasy novel.", "source": "manual"},
    )
    assert created.status_code == 201, created.text

    external = ExternalCandidate(
        candidate_id="openlibrary:OL1W",
        title="Discovered Online Book",
        author="Web Author",
        description="A fantasy discovered online.",
        cover_url=None,
        source="openlibrary",
        external_id="OL1W",
        source_url="https://openlibrary.org/works/OL1W",
        genres=[],
        tags=["Fantasy"],
        metadata_available=True,
    )

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return agentic_service.ExtractedPreferences(genres=["fantasy"]), list(retrieval), retrieval

    captured = {}

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["ids"] = [c.book_id for c in candidates]
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits the request." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: _FakeIndex())
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [external])
    monkeypatch.setattr(agentic_service, "get_embedding_provider", lambda: _FakeProvider())
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy discovered online", "limit": 4},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "agentic"
    assert "openlibrary:OL1W" in captured["ids"]

    external_items = [
        item for item in payload["recommendations"] if item.get("external_book")
    ]
    assert len(external_items) == 1
    assert external_items[0]["book"] is None
    assert external_items[0]["external_book"]["source_url"] == (
        "https://openlibrary.org/works/OL1W"
    )
    assert external_items[0]["source_reference"]["url"] == (
        "https://openlibrary.org/works/OL1W"
    )

    local_items = [item for item in payload["recommendations"] if item.get("book")]
    assert len(local_items) == 1
    assert local_items[0]["external_book"] is None


def test_external_only_discovery_when_local_pool_empty(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    assert client.put(
        "/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]}
    ).status_code == 200

    external = ExternalCandidate(
        candidate_id="openlibrary:OL7W",
        title="Only External Book",
        author="Web Author",
        description="A fantasy discovered online.",
        cover_url=None,
        source="openlibrary",
        external_id="OL7W",
        source_url="https://openlibrary.org/works/OL7W",
        genres=[],
        tags=["Fantasy"],
        metadata_available=True,
    )

    captured = {}

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["ids"] = [c.book_id for c in candidates]
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [external])
    monkeypatch.setattr(agentic_service, "get_embedding_provider", lambda: _FakeProvider())
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy online only", "limit": 4},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "agentic"
    assert captured["ids"] == ["openlibrary:OL7W"]
    assert len(payload["recommendations"]) == 1
    assert payload["recommendations"][0]["external_book"]["candidate_id"] == (
        "openlibrary:OL7W"
    )
    assert payload["recommendations"][0]["book"] is None


def test_external_scoring_includes_deterministic_component():
    import backend.services.agentic_discovery_service as agentic_service

    class _OrthogonalProvider:
        def embed(self, texts):
            # Query vector [1,0]; document vector [0,1] -> cosine 0.
            return [[1.0, 0.0], [0.0, 1.0]]

    candidate = ExternalCandidate(
        candidate_id="openlibrary:OL8W",
        title="Fantasy Academy",
        author="Author",
        description="A fantasy academy story.",
        cover_url=None,
        source="openlibrary",
        external_id="OL8W",
        source_url="https://openlibrary.org/works/OL8W",
        genres=[],
        tags=[],
        metadata_available=True,
    )

    ranked = agentic_service._rank_external(
        "fantasy",
        [candidate],
        _OrthogonalProvider(),
        5,
        ["Fantasy"],
        {},
    )

    # Semantic relevance is below floor (0), but the deterministic genre match
    # still contributes 0.30 * 100 = 30, so external is not unfairly zeroed.
    assert ranked[0]["score"] == 30.0
    assert "Fantasy" in ranked[0]["matching_genres"]

def _install_local_book(client, auth_headers):
    profile = client.put(
        "/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]}
    )
    assert profile.status_code == 200, profile.text
    response = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Local Book", "description": "A local novel.", "source": "manual"},
    )
    assert response.status_code == 201, response.text


def _patch_discovery_and_evaluation(monkeypatch, agentic_service, external):
    class _Provider:
        def embed(self, texts):
            return [[1.0, 0.0] for _ in texts]

    class _Index:
        def sync_books(self, books):
            pass

        def search(self, query, eligible_ids, limit):
            return {book_id: 0.9 for book_id in eligible_ids}

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return (
            agentic_service.ExtractedPreferences(),
            list(retrieval),
            retrieval,
        )

    def fake_evaluation(query, preferences, candidates, ranked):
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: _Index())
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: external)
    monkeypatch.setattr(agentic_service, "get_embedding_provider", lambda: _Provider())
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )


def test_diagnostics_report_nonzero_counts_without_changing_results(
    client, auth_headers, monkeypatch, caplog
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    _install_local_book(client, auth_headers)

    external = ExternalCandidate(
        candidate_id="openlibrary:OL1W",
        title="External Book",
        author="Author",
        description="A novel.",
        cover_url=None,
        source="openlibrary",
        external_id="OL1W",
        source_url="https://openlibrary.org/works/OL1W",
        genres=[],
        tags=["Fantasy"],
        metadata_available=True,
    )
    _patch_discovery_and_evaluation(monkeypatch, agentic_service, [external])
    caplog.set_level(logging.INFO, logger="novelnexus.backend.agentic_discovery")

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "a novel", "limit": 4},
    )

    assert response.status_code == 200, response.text
    assert len(response.json()["recommendations"]) == 2
    assert "stage=external_raw count=1" in caplog.text
    assert "retained=1" in caplog.text
    assert "stage=crew2_inputs count=2" in caplog.text
    assert "stage=response count=2" in caplog.text


def test_diagnostics_report_zero_counts_without_changing_results(
    client, auth_headers, monkeypatch, caplog
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    _install_local_book(client, auth_headers)
    _patch_discovery_and_evaluation(monkeypatch, agentic_service, [])
    caplog.set_level(logging.INFO, logger="novelnexus.backend.agentic_discovery")

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "a novel", "limit": 4},
    )

    assert response.status_code == 200, response.text
    assert len(response.json()["recommendations"]) == 1
    assert "stage=external_raw count=0" in caplog.text
    assert "stage=response count=1" in caplog.text


def test_long_preference_paragraph_produces_concise_queries():
    import backend.services.agentic_discovery_service as agentic_service

    paragraph = (
        "I would like a hopeful progression fantasy with a clever underdog "
        "protagonist, found family, a detailed magic system, and a slow-burn "
        "subplot set in a sprawling city, about 300 pages long."
    )
    prefs = agentic_service.ExtractedPreferences(
        genres=["progression fantasy"],
        preferred_themes=["found family"],
        preferred_tones=["hopeful"],
        pacing=["slow"],
        desired_length=["long"],
    )
    queries = agentic_service.build_external_queries(paragraph, prefs)
    assert 1 <= len(queries) <= 3
    assert all(len(q) <= 60 for q in queries)
    assert paragraph not in queries
    assert all(q != "fantasy" for q in queries)


def test_original_prompt_is_passed_to_evaluation(client, auth_headers, monkeypatch):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    _install_local_book(client, auth_headers)

    paragraph = (
        "A hopeful progression fantasy with found family and a clever protagonist "
        "in a detailed magic system."
    )
    captured = {}

    class _Provider:
        def embed(self, texts):
            return [[1.0, 0.0] for _ in texts]

    class _Index:
        def sync_books(self, books):
            pass

        def search(self, query, eligible_ids, limit):
            return {book_id: 0.9 for book_id in eligible_ids}

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return agentic_service.ExtractedPreferences(), list(retrieval), retrieval

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["query"] = query
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: _Index())
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [])
    monkeypatch.setattr(agentic_service, "get_embedding_provider", lambda: _Provider())
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": paragraph, "limit": 4},
    )

    assert response.status_code == 200, response.text
    assert captured["query"] == paragraph


# ---------------------------------------------------------------------------
# External relevance gate and zero-score exclusion
# ---------------------------------------------------------------------------


def _ext(cid, title, description=None, tags=None):
    return ExternalCandidate(
        candidate_id=cid,
        title=title,
        author="A",
        description=description,
        cover_url=None,
        source="openlibrary",
        external_id=cid.split(":")[-1],
        source_url="https://openlibrary.org/works/" + cid.split(":")[-1],
        genres=[],
        tags=tags or [],
        metadata_available=bool(description or tags),
    )


def test_nonfiction_rejected_for_fantasy_request():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OL1W", "Faszination Westernreiten", "Nonfiction about horse riding.", ["Nonfiction"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_conference_paper_rejected_for_fantasy_request():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OL2W", "Conference papers, NZARE 2001", "Academic research.", ["Conference"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_relevant_fantasy_with_metadata_retained():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OL3W", "Fantasy Academy", "A fantasy magic school.", ["Fantasy"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is True


def test_incomplete_metadata_is_conservative():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OL4W", "Unknown Book")
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_less_known_book_not_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OL5W", "Obscure Fantasy Tale", tags=["Fantasy"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is True


def test_zero_score_external_does_not_enter_crew2(client, auth_headers, monkeypatch):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    _install_local_book(client, auth_headers)

    # Relevant by tag, but orthogonal embedding and no title/description genre
    # match -> deterministic 0 and semantic 0 -> hybrid 0.
    external = _ext("openlibrary:OL6W", "Obscure Book", tags=["Fantasy"])
    captured = {}

    class _Provider:
        def embed(self, texts):
            return [[1.0, 0.0], [0.0, 1.0]]

    class _Index:
        def sync_books(self, books):
            pass

        def search(self, query, eligible_ids, limit):
            return {book_id: 0.9 for book_id in eligible_ids}

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return agentic_service.ExtractedPreferences(), list(retrieval), retrieval

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["ids"] = [c.book_id for c in candidates]
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: _Index())
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [external])
    monkeypatch.setattr(agentic_service, "get_embedding_provider", lambda: _Provider())
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy", "limit": 4},
    )

    assert response.status_code == 200, response.text
    # Only the local candidate reaches Crew 2; the zero-score external is gated.
    assert captured["ids"] == [1]
    assert len(response.json()["recommendations"]) == 1


# ---------------------------------------------------------------------------
# Final false-positive regressions
# ---------------------------------------------------------------------------


def test_actual_tour_of_the_world_metadata_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext(
        "openlibrary:OL42823332W",
        "A TOUR OF THE WORLD",
        "The document aims to promote awareness about global political divisions for students preparing for interviews and tests; 197 nation-states, demographics, geography, history, economies.",
        [
            "Political Geography", "Global Politics", "Geopolitics",
            "International Relations", "Nation States", "World Geography",
        ],
    )
    # Even with a single-word theme that previously matched the title.
    assert a.is_relevant_external(candidate, ["Fantasy"], {"preferred_themes": ["world"]}) is False


def test_geopolitical_nonfiction_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OL7W", "Geopolitics of the 21st Century", tags=["Geopolitics"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_travel_reference_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OL8W", "World Travel Reference Atlas", tags=["Travel", "Reference"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_low_score_external_below_threshold_not_in_crew2(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    _install_local_book(client, auth_headers)

    external = _ext("openlibrary:OL9W", "Fantasy Obscure", tags=["Fantasy"])
    captured = {}

    class _Index:
        def sync_books(self, books):
            pass

        def search(self, query, eligible_ids, limit):
            return {book_id: 0.9 for book_id in eligible_ids}

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return agentic_service.ExtractedPreferences(), list(retrieval), retrieval

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["ids"] = [c.book_id for c in candidates]
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: _Index())
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [external])
    monkeypatch.setattr(
        agentic_service,
        "_rank_external",
        lambda *a, **k: [
            {
                "external_book": {
                    "candidate_id": "openlibrary:OL9W",
                    "title": "Fantasy Obscure",
                    "author": "A",
                    "description": None,
                    "cover_url": None,
                    "source": "openlibrary",
                    "external_id": "OL9W",
                    "source_url": "https://openlibrary.org/works/OL9W",
                    "genres": [],
                    "tags": ["Fantasy"],
                    "metadata_available": True,
                },
                "score": 2.0,
                "explanation": "x",
                "matching_preferences": [],
                "matching_genres": [],
                "matching_evidence": [],
            }
        ],
    )
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy", "limit": 4},
    )

    assert response.status_code == 200, response.text
    assert captured["ids"] == [1]
    assert len(response.json()["recommendations"]) == 1


# ---------------------------------------------------------------------------
# Ambiguous nonfiction words in legitimate fantasy titles (false negatives)
# ---------------------------------------------------------------------------


def test_map_of_magic_fantasy_not_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OLMAPW", "A Map of Magic", tags=["Fantasy"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is True


def test_nation_of_souls_fantasy_not_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OLNATW", "Nation of Souls", tags=["Fantasy"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is True


def test_paper_kingdom_fantasy_not_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OLPAPW", "The Paper Kingdom", tags=["Fantasy"])
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is True


def test_political_themes_fantasy_not_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext(
        "openlibrary:OLPOLW",
        "A fantasy novel containing political themes",
        tags=["Fantasy"],
    )
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is True


def test_ambiguous_title_with_multiword_theme_evidence_accepted():
    import backend.services.agentic_discovery_service as a

    # No structured genre, but an explicit multi-word theme in the description.
    candidate = _ext(
        "openlibrary:OLMULW",
        "A Map of Lost Kingdoms",
        "A sweeping found family saga about an enchanted map.",
        tags=[],
    )
    assert (
        a.is_relevant_external(
            candidate, ["Fantasy"], {"preferred_themes": ["found family"]}
        )
        is True
    )


# ---------------------------------------------------------------------------
# Genuine nonfiction remains rejected
# ---------------------------------------------------------------------------


def test_academic_conference_proceedings_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext(
        "openlibrary:OLCONFW",
        "Proceedings of the Annual Academic Conference",
        tags=["Academic", "Conference"],
    )
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_geopolitics_textbook_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext(
        "openlibrary:OLGEOW",
        "Geopolitics: A Textbook",
        tags=["Geopolitics", "Textbook"],
    )
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_travel_reference_guide_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext(
        "openlibrary:OLTRAVW", "Travel Reference Guide", tags=["Travel", "Reference"]
    )
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


def test_political_geography_reference_rejected():
    import backend.services.agentic_discovery_service as a

    candidate = _ext(
        "openlibrary:OLPOLGW",
        "Political Geography Reference Work",
        tags=["Political", "Geography", "Reference"],
    )
    assert a.is_relevant_external(candidate, ["Fantasy"], {}) is False


# ---------------------------------------------------------------------------
# Incomplete metadata: insufficient evidence vs confirmed nonfiction
# ---------------------------------------------------------------------------


def test_missing_description_is_insufficient_not_nonfiction():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OLNODESCW", "Unknown Book")
    accepted, reason, _evidence = a._external_relevance_decision(
        candidate, ["Fantasy"], {}
    )
    assert accepted is False
    assert reason == "no_positive_evidence"


def test_missing_subjects_with_ambiguous_title_is_insufficient():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OLNOSUBW", "Mystery of the Map")
    accepted, reason, evidence = a._external_relevance_decision(
        candidate, ["Fantasy"], {}
    )
    assert accepted is False
    assert reason == "no_positive_evidence"
    assert evidence["ambiguous_markers"] == ["map"]
    assert evidence["decisive_markers"] == []


def test_missing_author_is_handled_safely():
    import backend.services.agentic_discovery_service as a
    from backend.services.external_book_source import ExternalCandidate

    candidate = ExternalCandidate(
        candidate_id="openlibrary:OLNOAUTHW",
        title="Fantasy Academy",
        author=None,
        description="A magic school.",
        cover_url=None,
        source="openlibrary",
        external_id="OLNOAUTHW",
        source_url="https://openlibrary.org/works/OLNOAUTHW",
        genres=[],
        tags=["Fantasy"],
        metadata_available=True,
    )
    accepted, reason, evidence = a._external_relevance_decision(
        candidate, ["Fantasy"], {}
    )
    assert accepted is True
    assert reason == "accepted"
    assert evidence["author"] is None


def test_confirmed_nonfiction_reason_is_distinct_from_insufficient():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OLDECW", "Academic Conference", tags=["Academic"])
    accepted, reason, _evidence = a._external_relevance_decision(
        candidate, ["Fantasy"], {}
    )
    assert accepted is False
    assert reason == "rejected_nonfiction"


# ---------------------------------------------------------------------------
# Existing behavior preserved
# ---------------------------------------------------------------------------


def test_single_generic_theme_word_does_not_establish_relevance():
    import backend.services.agentic_discovery_service as a

    candidate = _ext("openlibrary:OLWORLDW", "World of Wonder")
    assert (
        a.is_relevant_external(candidate, ["Fantasy"], {"preferred_themes": ["world"]})
        is False
    )


def test_relevance_diagnostics_logged_per_candidate(
    client, auth_headers, monkeypatch, caplog
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    _install_local_book(client, auth_headers)

    # One genuine nonfiction (decisive marker) and one ambiguous-word fantasy.
    nonfiction = _ext("openlibrary:OLDIAGW", "Academic Conference", tags=["Academic"])
    fantasy = _ext("openlibrary:OLDIAGF", "A Map of Magic", tags=["Fantasy"])
    _patch_discovery_and_evaluation(monkeypatch, agentic_service, [nonfiction, fantasy])
    caplog.set_level(logging.INFO, logger="novelnexus.backend.agentic_discovery")

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "a fantasy novel", "limit": 4},
    )

    assert response.status_code == 200, response.text
    assert "stage=external_relevance" in caplog.text
    assert "candidate_id=openlibrary:OLDIAGW" in caplog.text
    assert "reason=rejected_nonfiction" in caplog.text
    assert "candidate_id=openlibrary:OLDIAGF" in caplog.text
    assert "reason=accepted" in caplog.text
    # The raw preference/query paragraph is never written to the log.
    assert "a fantasy novel" not in caplog.text
