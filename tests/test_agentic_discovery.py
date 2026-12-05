import json
import sys
from types import ModuleType, SimpleNamespace

import pytest
from pydantic import BaseModel, ConfigDict

from backend.schemas.evaluation import (
    CandidateEvaluationEvidence,
    CandidateEvaluationInput,
    CandidateEvaluationOutput,
    CandidateEvaluationSet,
    RankedCandidateOutput,
    RecommendationAnalystOutput,
    ReviewFindingOutput,
    SourceRatingEvidence,
    SourceReviewEvidence,
)
from backend.services.agentic_discovery_service import (
    CandidateSelection,
    ExtractedPreferences,
    keep_explicit_query_preferences,
    run_discovery_crew,
    run_evaluation_and_recommendation_crew,
)
from backend.services.novel_evaluation import (
    build_evaluation_input,
    build_suitability_evaluation,
)


def _fake_book(book_id, *, source="manual", external_id=None):
    return SimpleNamespace(
        id=book_id,
        title="Fantasy Academy",
        author="A. Author",
        description="A student learns magic.",
        source=source,
        external_id=external_id,
        genres=[],
        themes=[],
        tags=[],
        tone=None,
        pacing=None,
        length_category=None,
    )


# ---------------------------------------------------------------------------
# Preference extraction
# ---------------------------------------------------------------------------


def test_extracted_preferences_are_restricted_to_explicit_query_phrases():
    extracted = ExtractedPreferences(
        genres=["Fantasy", "Romance"],
        preferred_themes=["found family"],
        content_to_avoid=["gore"],
    )

    filtered = keep_explicit_query_preferences(
        "A fantasy academy story with found family; please avoid gore.", extracted
    )

    assert filtered.genres == ["Fantasy"]
    assert filtered.preferred_themes == ["found family"]
    assert filtered.content_to_avoid == ["gore"]


# ---------------------------------------------------------------------------
# Crew 1: preference + discovery (Chroma tool)
# ---------------------------------------------------------------------------


def test_preference_and_discovery_crew_are_sequential_and_call_chroma_tool(monkeypatch):
    state = {}

    class FakeLLM:
        def __init__(self, **kwargs):
            state["llm"] = kwargs

    class FakeAgent:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class FakeTask:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class FakeProcess:
        sequential = "sequential"

    class FakeCrew:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)
            state["crew"] = self

        def kickoff(self, inputs):
            tool = self.agents[1].tools[0]
            raw = tool._run(query=inputs["query"])
            ids = [item["book_id"] for item in json.loads(raw)]
            return SimpleNamespace(
                tasks_output=[
                    SimpleNamespace(
                        pydantic=ExtractedPreferences(genres=["fantasy"])
                    ),
                    SimpleNamespace(pydantic=CandidateSelection(book_ids=ids)),
                ]
            )

    class FakeBaseTool(BaseModel):
        model_config = ConfigDict(arbitrary_types_allowed=True)
        name: str
        description: str
        args_schema: type[BaseModel]

    # Mock the llm_provider module to return our FakeLLM
    import backend.services.llm_provider as llm_provider_module
    original_create_llm = llm_provider_module.create_llm
    monkeypatch.setattr(
        llm_provider_module, "create_llm", lambda: FakeLLM(model="ollama/llama3.2:latest", base_url="http://127.0.0.1:11434", temperature=0)
    )

    crew_module = ModuleType("crewai")
    crew_module.Agent = FakeAgent
    crew_module.Crew = FakeCrew
    crew_module.LLM = FakeLLM
    crew_module.Process = FakeProcess
    crew_module.Task = FakeTask
    tools_module = ModuleType("crewai.tools")
    tools_module.BaseTool = FakeBaseTool
    monkeypatch.setitem(sys.modules, "crewai", crew_module)
    monkeypatch.setitem(sys.modules, "crewai.tools", tools_module)

    book = _fake_book(5)

    class FakeIndex:
        def search(self, query, eligible_ids, limit):
            assert query == "fantasy school"
            assert eligible_ids == [5]
            return {5: 0.82}

    prefs, selected, retrieval = run_discovery_crew(
        "fantasy school", [book], index=FakeIndex(), retrieved_ids=[5]
    )

    assert len(state["crew"].tasks) == 2
    assert state["crew"].process == FakeProcess.sequential
    assert state["crew"].tasks[1].context == [state["crew"].tasks[0]]
    # The preference analyst shares the configured LLM provider model.
    # Default provider is Ollama; model should start with "ollama/".
    assert state["llm"]["model"].startswith("ollama/")
    assert state["llm"]["temperature"] == 0
    assert prefs.genres == ["fantasy"]
    assert selected == [5]
    assert retrieval == {5: 0.82}


# ---------------------------------------------------------------------------
# Crew 2: evaluation + recommendation
# ---------------------------------------------------------------------------


def _install_fake_crew(monkeypatch, state, tasks_output):
    class FakeLLM:
        def __init__(self, **kwargs):
            state["llm"] = kwargs

    class FakeAgent:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class FakeTask:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class FakeProcess:
        sequential = "sequential"

    class FakeCrew:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)
            state["crew"] = self

        def kickoff(self, inputs):
            state["inputs"] = inputs
            return SimpleNamespace(tasks_output=tasks_output)

    # Mock the llm_provider module to return our FakeLLM
    import backend.services.llm_provider as llm_provider_module
    monkeypatch.setattr(
        llm_provider_module, "create_llm", lambda: FakeLLM(model="ollama/llama3.2:latest", base_url="http://127.0.0.1:11434", temperature=0)
    )

    crew_module = ModuleType("crewai")
    crew_module.Agent = FakeAgent
    crew_module.Crew = FakeCrew
    crew_module.LLM = FakeLLM
    crew_module.Process = FakeProcess
    crew_module.Task = FakeTask
    monkeypatch.setitem(sys.modules, "crewai", crew_module)


def test_evaluation_and_recommendation_crew_pass_scored_candidates(monkeypatch):
    state = {}

    candidate = CandidateEvaluationInput(
        book_id=9,
        title="Fantasy Academy",
        author="A. Author",
        description="A magic school.",
        genres=["Fantasy"],
        source="manual",
    )
    ranked = [
        {
            "book": SimpleNamespace(id=9),
            "score": 77.0,
        }
    ]

    tasks_output = [
        SimpleNamespace(
            pydantic=CandidateEvaluationSet(
                evaluations=[
                    CandidateEvaluationOutput(
                        book_id=9,
                        suitability="strong",
                        description_assessment="Fits the request.",
                    )
                ]
            )
        ),
        SimpleNamespace(
            pydantic=RecommendationAnalystOutput(
                ranked_candidates=[
                    RankedCandidateOutput(book_id=9, rationale="Best personal fit.")
                ]
            )
        ),
    ]
    _install_fake_crew(monkeypatch, state, tasks_output)

    evaluations, rationales, order = run_evaluation_and_recommendation_crew(
        "fantasy school", {"preferred_genres": ["Fantasy"]}, [candidate], ranked
    )

    # Candidate payload handed to the crew carries the backend hybrid score.
    payload = json.loads(state["inputs"]["candidates"])
    assert payload[0]["book_id"] == 9
    assert payload[0]["hybrid_score"] == 77.0
    assert state["crew"].process == "sequential"
    assert set(evaluations) == {9}
    assert rationales[9] == "Best personal fit."
    assert order == [9]


def test_evaluation_crew_rejects_candidate_id_mismatch(monkeypatch):
    state = {}
    candidate = CandidateEvaluationInput(
        book_id=9, title="Fantasy Academy", source="manual"
    )
    ranked = [{"book": SimpleNamespace(id=9), "score": 50.0}]

    tasks_output = [
        SimpleNamespace(
            pydantic=CandidateEvaluationSet(
                evaluations=[
                    CandidateEvaluationOutput(
                        book_id=999, suitability="weak"
                    )
                ]
            )
        ),
        SimpleNamespace(
            pydantic=RecommendationAnalystOutput(
                ranked_candidates=[RankedCandidateOutput(book_id=9, rationale="x")]
            )
        ),
    ]
    _install_fake_crew(monkeypatch, state, tasks_output)

    try:
        run_evaluation_and_recommendation_crew(
            "fantasy school", {}, [candidate], ranked
        )
    except ValueError as exc:
        assert "exactly once" in str(exc)
    else:
        raise AssertionError("Expected ValueError for candidate-ID mismatch")


def test_evaluation_crew_rejects_invalid_pydantic_output(monkeypatch):
    state = {}
    candidate = CandidateEvaluationInput(
        book_id=9, title="Fantasy Academy", source="manual"
    )
    ranked = [{"book": SimpleNamespace(id=9), "score": 50.0}]

    # First task returns the wrong pydantic type, which must fail validation.
    tasks_output = [
        SimpleNamespace(pydantic=RecommendationAnalystOutput(ranked_candidates=[])),
        SimpleNamespace(pydantic=RecommendationAnalystOutput(ranked_candidates=[])),
    ]
    _install_fake_crew(monkeypatch, state, tasks_output)

    try:
        run_evaluation_and_recommendation_crew("q", {}, [candidate], ranked)
    except ValueError as exc:
        assert "did not validate" in str(exc)
    else:
        raise AssertionError("Expected ValueError for invalid evaluation output")


# ---------------------------------------------------------------------------
# Evidence grounding: no fabrication, recurring findings need two reviews
# ---------------------------------------------------------------------------


def test_unsupported_ratings_and_reviews_are_never_fabricated():
    book = _fake_book(3, source="royalroad", external_id="123")
    candidate = build_evaluation_input(book, CandidateEvaluationEvidence())

    # The model cites evidence that does not exist in the (empty) source record.
    output = CandidateEvaluationOutput(
        book_id=3,
        suitability="strong",
        rating_evidence_ids=[0],
        rating_interpretation="Excellent rating.",
        review_evidence_ids=["ghost-review"],
        review_sentiment="positive",
        recurring_review_findings=[
            ReviewFindingOutput(
                kind="strength", finding="Great pacing", review_ids=["ghost-review", "ghost-review"]
            )
        ],
    )

    evaluation = build_suitability_evaluation(candidate, output)

    assert evaluation.rating_evidence_status == "unavailable"
    assert evaluation.ratings == []
    assert evaluation.rating_interpretation is None
    assert evaluation.review_evidence_status == "unavailable"
    assert evaluation.review_sentiment is None
    assert evaluation.review_count_assessed == 0
    assert evaluation.recurring_review_findings == []
    assert "Source rating and rating count unavailable" in evaluation.missing_data
    assert "Reader review data unavailable" in evaluation.missing_data


def test_recurring_findings_require_two_distinct_review_references():
    book = _fake_book(4)
    evidence = CandidateEvaluationEvidence(
        reviews=[
            SourceReviewEvidence(review_id="r1", source="royalroad", text="Loved it.", registrable_domain="royalroad.com"),
            SourceReviewEvidence(review_id="r2", source="other", text="Great read.", registrable_domain="other.com"),
        ],
    )
    candidate = build_evaluation_input(book, evidence)

    output = CandidateEvaluationOutput(
        book_id=4,
        suitability="strong",
        review_evidence_ids=["r1", "r2"],
        review_sentiment="positive",
        recurring_review_findings=[
            # Only one distinct review -> must be dropped.
            ReviewFindingOutput(
                kind="strength", finding="One reviewer only", review_ids=["r1", "r1"]
            ),
            # Two distinct domains -> kept.
            ReviewFindingOutput(
                kind="strength", finding="Widely praised", review_ids=["r1", "r2"]
            ),
        ],
    )

    evaluation = build_suitability_evaluation(candidate, output)

    assert evaluation.review_evidence_status == "available"
    assert evaluation.review_count_assessed == 2
    findings = {finding.finding: finding for finding in evaluation.recurring_review_findings}
    assert "One reviewer only" not in findings
    assert findings["Widely praised"].review_count == 2
    assert set(findings["Widely praised"].source_references) == {"r1", "r2"}


# ---------------------------------------------------------------------------
# Endpoint exercises the current agentic workflow end to end
# ---------------------------------------------------------------------------


def test_agentic_endpoint_uses_current_discovery_and_evaluation_workflows(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)

    assert client.put(
        "/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]}
    ).status_code == 200

    def add_book(title, description):
        response = client.post(
            "/books/",
            headers=auth_headers,
            json={"title": title, "description": description, "source": "manual"},
        )
        assert response.status_code == 201, response.text
        return response.json()

    saved = add_book("Saved Fantasy", "A fantasy novel already in the library.")
    candidate = add_book("Fantasy Academy", "A fantasy student studies magic.")
    assert client.post(
        f"/library/{saved['id']}", headers=auth_headers, json={}
    ).status_code == 201

    class FakeIndex:
        def __init__(self):
            self.synced_ids = []
            self.searched_ids = []

        def sync_books(self, books):
            self.synced_ids = [book.id for book in books]

        def search(self, query, eligible_ids, limit):
            self.searched_ids = list(eligible_ids)
            return {book_id: 0.90 for book_id in eligible_ids}

    index = FakeIndex()

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return (
            ExtractedPreferences(genres=["fantasy"]),
            list(retrieval),
            retrieval,
        )

    def fake_evaluation(query, preferences, candidates, ranked):
        evaluations = {
            candidate.book_id: CandidateEvaluationOutput(
                book_id=candidate.book_id,
                suitability="strong",
                description_assessment="Matches the requested fantasy academy setting.",
            )
            for candidate in candidates
        }
        rationales = {
            candidate.book_id: "A fantasy catalog match fits the request."
            for candidate in candidates
        }
        order = [candidate.book_id for candidate in candidates]
        return evaluations, rationales, order

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: index)
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [])
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(
        agentic_service,
        "run_evaluation_and_recommendation_crew",
        fake_evaluation,
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "A fantasy academy story", "limit": 4},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["mode"] == "agentic"
    result_ids = [item["book"]["id"] for item in payload["recommendations"]]
    assert candidate["id"] in result_ids
    assert saved["id"] not in index.searched_ids
    assert saved["id"] not in result_ids
    first = payload["recommendations"][0]
    assert "personal-suitability rationale" in first["explanation"]
    assert first["evaluation"]["suitability"] == "strong"
    assert first["evaluation"]["rating_evidence_status"] == "unavailable"


def test_agentic_failure_uses_existing_deterministic_fallback(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    monkeypatch.setattr(
        agentic_service,
        "search_with_agents",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("offline")),
    )
    client.put("/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]})
    created = client.post(
        "/books/",
        headers=auth_headers,
        json={"title": "Fantasy Journey", "genres": ["Fantasy"]},
    )
    assert created.status_code == 201

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy adventure"},
    )

    assert response.status_code == 200
    assert response.json()["mode"] == "deterministic_fallback"
    assert "Local AI discovery is unavailable" in response.json()["message"]


def test_evaluation_and_recommendation_crew_serializes_source_evidence(monkeypatch):
    """The Evaluation Analyst payload must carry genuine rating/review evidence."""
    state = {}

    candidate = CandidateEvaluationInput(
        book_id=42,
        title="Mother of Learning",
        author="nobody103",
        description="A time-loop academy fantasy.",
        source="royalroad",
        external_id="21220",
        source_evidence=CandidateEvaluationEvidence(
            ratings=[
                SourceRatingEvidence(
                    source="royalroad",
                    average_rating=4.3,
                    rating_count=880,
                    rating_scale=5,
                    reference_url="https://www.royalroad.com/fiction/21220",
                )
            ],
            reviews=[
                SourceReviewEvidence(
                    review_id="r-100",
                    source="royalroad",
                    text="A genuinely great read.",
                    reference_url="https://www.royalroad.com/fiction/21220?review=r-100",
                )
            ],
        ),
    )
    ranked = [{"book": SimpleNamespace(id=42), "score": 88.0}]

    tasks_output = [
        SimpleNamespace(
            pydantic=CandidateEvaluationSet(
                evaluations=[
                    CandidateEvaluationOutput(book_id=42, suitability="strong")
                ]
            )
        ),
        SimpleNamespace(
            pydantic=RecommendationAnalystOutput(
                ranked_candidates=[RankedCandidateOutput(book_id=42, rationale="Fits.")]
            )
        ),
    ]
    _install_fake_crew(monkeypatch, state, tasks_output)

    run_evaluation_and_recommendation_crew("time loop", {}, [candidate], ranked)

    payload = json.loads(state["inputs"]["candidates"])
    assert payload[0]["book_id"] == 42
    rating = payload[0]["source_evidence"]["ratings"][0]
    assert rating["average_rating"] == 4.3
    assert rating["rating_count"] == 880
    review = payload[0]["source_evidence"]["reviews"][0]
    assert review["review_id"] == "r-100"
    assert review["text"] == "A genuinely great read."
    assert review["reference_url"].endswith("review=r-100")


def test_evidence_enrichment_is_limited_but_full_pool_is_preserved(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    assert client.put(
        "/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]}
    ).status_code == 200

    created_ids = []
    for external_id in ("1", "2", "3"):
        response = client.post(
            "/books/",
            headers=auth_headers,
            json={
                "title": f"Fantasy Book {external_id}",
                "description": "A fantasy academy story.",
                "source": "royalroad",
                "external_id": external_id,
            },
        )
        assert response.status_code == 201, response.text
        created_ids.append(response.json()["id"])

    class FakeIndex:
        def sync_books(self, books):
            pass

        def search(self, query, eligible_ids, limit):
            return {book_id: 0.9 for book_id in eligible_ids}

    def fake_discovery(query, books, *, index, retrieved_ids):
        retrieval = index.search(query, retrieved_ids, 10)
        return ExtractedPreferences(), list(retrieval), retrieval

    evidence_calls = []

    def fake_evidence(book):
        evidence_calls.append(book.id)
        return CandidateEvaluationEvidence(
            ratings=[
                SourceRatingEvidence(
                    source="royalroad",
                    average_rating=4.0,
                    rating_count=10,
                    rating_scale=5,
                )
            ]
        )

    captured = {}

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["candidates"] = candidates
        captured["ranked"] = ranked
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "get_chroma_book_index", lambda: FakeIndex())
    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [])
    monkeypatch.setattr(agentic_service, "run_discovery_crew", fake_discovery)
    monkeypatch.setattr(agentic_service, "_default_evidence_provider", lambda: fake_evidence)
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy academy", "limit": 1},
    )

    assert response.status_code == 200, response.text
    assert response.json()["mode"] == "agentic"

    # Crew 2 candidate pool is now limited to control latency (max 8 or limit).
    # Only the top `limit` candidates are evaluated and ranked.
    assert len(captured["candidates"]) == 1
    # Only the single top-ranked candidate was enriched (one evidence fetch).
    top_id = captured["ranked"][0]["book"].id
    assert evidence_calls == [top_id]
    enriched = [c for c in captured["candidates"] if c.source_evidence.ratings]
    assert len(enriched) == 1
    assert enriched[0].book_id == top_id

# ---------------------------------------------------------------------------
# Candidate ID validation: exact-once with int/str canonicalization
# ---------------------------------------------------------------------------


def _eval_set_output(ids):
    return SimpleNamespace(
        pydantic=CandidateEvaluationSet(
            evaluations=[
                CandidateEvaluationOutput(book_id=i, suitability="strong") for i in ids
            ]
        )
    )


def _ranked_output(ids):
    return SimpleNamespace(
        pydantic=RecommendationAnalystOutput(
            ranked_candidates=[
                RankedCandidateOutput(book_id=i, rationale="Fits.") for i in ids
            ]
        )
    )


def _run_with_outputs(monkeypatch, candidates, ranked, eval_ids, ranked_ids):
    state = {}
    _install_fake_crew(
        monkeypatch, state, [_eval_set_output(eval_ids), _ranked_output(ranked_ids)]
    )
    return run_evaluation_and_recommendation_crew("q", {}, candidates, ranked)


def test_local_id_returned_as_numeric_string_is_accepted(monkeypatch):
    candidate = CandidateEvaluationInput(book_id=9, title="X", source="manual")
    ranked = [{"book": SimpleNamespace(id=9), "score": 50.0}]
    evaluations, rationales, order = _run_with_outputs(
        monkeypatch, [candidate], ranked, [9], ["9"]
    )
    assert order == [9]
    assert set(evaluations) == {9}
    assert set(rationales) == {9}


def test_mixed_integer_and_external_string_ids(monkeypatch):
    candidates = [
        CandidateEvaluationInput(book_id=9, title="Local", source="manual"),
        CandidateEvaluationInput(
            book_id="openlibrary:OL29206818W", title="Web", source="openlibrary"
        ),
    ]
    ranked = [
        {"book": SimpleNamespace(id=9), "score": 50.0},
        {"external_book": {"candidate_id": "openlibrary:OL29206818W"}, "score": 40.0},
    ]
    _, _, order = _run_with_outputs(
        monkeypatch,
        candidates,
        ranked,
        [9, "openlibrary:OL29206818W"],
        ["9", "openlibrary:OL29206818W"],
    )
    assert order == [9, "openlibrary:OL29206818W"]


def test_missing_candidate_is_rejected(monkeypatch):
    candidate = CandidateEvaluationInput(book_id=9, title="X", source="manual")
    ranked = [{"book": SimpleNamespace(id=9), "score": 50.0}]
    with pytest.raises(ValueError):
        _run_with_outputs(monkeypatch, [candidate], ranked, [9], [])


def test_duplicate_candidate_is_rejected(monkeypatch):
    candidate = CandidateEvaluationInput(book_id=9, title="X", source="manual")
    ranked = [{"book": SimpleNamespace(id=9), "score": 50.0}]
    with pytest.raises(ValueError):
        _run_with_outputs(monkeypatch, [candidate], ranked, [9], [9, 9])


def test_unexpected_candidate_is_rejected(monkeypatch):
    candidate = CandidateEvaluationInput(book_id=9, title="X", source="manual")
    ranked = [{"book": SimpleNamespace(id=9), "score": 50.0}]
    with pytest.raises(ValueError):
        _run_with_outputs(monkeypatch, [candidate], ranked, [9], [9, 10])
