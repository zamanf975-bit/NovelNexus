"""Regression tests for four-agent recommendation quality failures.

Covered live failures:
- Cultivation novels recommended despite "Exclude cultivation".
- Harem novels recommended despite "Exclude harem".
- Candidates with insufficient evidence presented as recommendations.
- Unsuitable low-relevance candidates included just to fill the count.
"""

from datetime import datetime
from types import SimpleNamespace

from backend.services.external_book_source import ExternalCandidate
from backend.services.recommendation_scoring import score_book, score_external_candidate
from backend.services.semantic_recommendation_service import rank_books


class _Embedder:
    """Give every book identical high similarity (dragon -> query vector)."""

    def embed(self, texts):
        vectors = []
        for text in texts:
            if text.casefold().startswith("query:") or "dragon" in text.casefold():
                vectors.append([1.0, 0.0])
            else:
                vectors.append([0.7, (1.0 - 0.7**2) ** 0.5])
        return vectors


def _book(book_id, title, description, *, genres=None, tags=None):
    now = datetime(2026, 1, 1)
    return SimpleNamespace(
        id=book_id,
        title=title,
        author="Test Author",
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


def _external(**overrides):
    fields = {
        "premise": "A fantasy progression novel about a dragon rider who climbs.",
        "description": "A fantasy progression novel about a dragon rider who climbs.",
        "protagonist": "Kael",
        "tags": ["progression"],
        "genres": ["Fantasy"],
        "publication_info": "Ongoing",
        "extracted_content": "",
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


# ---------------------------------------------------------------------------
# Hard exclusions: local catalog scoring
# ---------------------------------------------------------------------------

def test_cultivation_is_hard_rejected_in_local_scoring():
    book = _book(
        1,
        "Cradle-like Tale",
        "A progression fantasy about cultivation realms and sect advancement.",
        genres=[SimpleNamespace(name="Fantasy")],
    )
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.score == 0.0
    assert result.positive_score == 0.0
    assert result.avoided_matches == ("cultivation",)


def test_xianxia_tag_is_rejected_as_cultivation_alias():
    book = _book(
        1,
        "Sect Path",
        "A journey of martial advancement.",
        tags=[SimpleNamespace(name="Xianxia")],
    )
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.score == 0.0
    assert result.avoided_matches == ("cultivation",)


def test_harem_tag_is_hard_rejected_in_local_scoring():
    book = _book(
        1,
        "Romance Academy",
        "A fantasy romance.",
        tags=[SimpleNamespace(name="Harem")],
    )
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["harem"]})
    assert result.score == 0.0
    assert result.avoided_matches == ("harem",)


def test_negated_exclusion_mention_is_not_rejected():
    book = _book(
        1,
        "Clean Mystery Fantasy",
        "A fantasy mystery with no cultivation and no harem, focused on clues.",
        genres=[SimpleNamespace(name="Fantasy")],
    )
    result = score_book(
        book, ["Fantasy"], {"content_to_avoid": ["cultivation", "harem"]}
    )
    assert result.avoided_matches == ()
    assert result.score > 0


def test_eligible_local_book_remains_eligible():
    book = _book(
        1,
        "Dragon Mystery",
        "A fantasy mystery about a dragon and a clever thief.",
        genres=[SimpleNamespace(name="Fantasy")],
    )
    result = score_book(
        book, ["Fantasy"], {"content_to_avoid": ["cultivation", "harem"]}
    )
    assert result.score > 0
    assert result.avoided_matches == ()


# ---------------------------------------------------------------------------
# Hard exclusions: external candidate scoring
# ---------------------------------------------------------------------------

def test_harem_external_candidate_is_hard_rejected():
    candidate = _external(premise="A harem fantasy with multiple heroines.")
    result = score_external_candidate(
        candidate, ["Fantasy"], {"content_to_avoid": ["harem"]}
    )
    assert result.score == 0.0
    assert result.avoided_matches == ("harem",)


def test_cultivation_external_candidate_is_hard_rejected():
    candidate = _external(tags=["cultivation", "progression"])
    result = score_external_candidate(
        candidate, ["Fantasy"], {"content_to_avoid": ["cultivation"]}
    )
    assert result.score == 0.0
    assert result.avoided_matches == ("cultivation",)


def test_eligible_external_candidate_remains_eligible():
    candidate = _external()
    result = score_external_candidate(
        candidate, ["Fantasy"], {"content_to_avoid": ["cultivation", "harem"]}
    )
    assert result.score > 0
    assert result.avoided_matches == ()


# ---------------------------------------------------------------------------
# Final selection: fewer results instead of filler
# ---------------------------------------------------------------------------

def test_rank_books_returns_fewer_than_limit_when_only_one_eligible():
    cultivation = _book(
        1,
        "Dragon Cultivation Path",
        "A dragon story about cultivation realms.",
        genres=[SimpleNamespace(name="Fantasy")],
    )
    eligible = _book(
        2,
        "Dragon Mystery",
        "A dragon story about solving a mystery.",
        genres=[SimpleNamespace(name="Fantasy")],
    )
    results = rank_books(
        "dragon story",
        [cultivation, eligible],
        ["Fantasy"],
        {"content_to_avoid": ["cultivation"]},
        _Embedder(),
        10,
    )
    assert [item["book"].id for item in results] == [2]


def test_rank_books_returns_empty_when_all_candidates_excluded():
    cultivation = _book(
        1,
        "Dragon Cultivation Path",
        "A dragon story about cultivation realms.",
    )
    results = rank_books(
        "dragon story",
        [cultivation],
        ["Fantasy"],
        {"content_to_avoid": ["cultivation"]},
        _Embedder(),
        10,
    )
    assert results == []


# ---------------------------------------------------------------------------
# Insufficient evidence: external candidates without description/premise
# ---------------------------------------------------------------------------

def test_external_candidate_without_description_or_premise_is_not_recommended(
    client, auth_headers, monkeypatch
):
    import backend.services.agentic_discovery_service as agentic_service
    import backend.services.semantic_recommendation_service as semantic_service
    from backend.schemas.evaluation import CandidateEvaluationOutput

    monkeypatch.setattr(semantic_service.settings, "agentic_discovery_enabled", True)
    monkeypatch.setattr(semantic_service.settings, "semantic_recommendations_enabled", False)
    assert client.put(
        "/profile/", headers=auth_headers, json={"preferred_genres": ["Fantasy"]}
    ).status_code == 200

    # Structured genre evidence makes the candidate "relevant", but it has no
    # description or premise at all: insufficient evidence to recommend.
    unevidenced = ExternalCandidate(
        candidate_id="openlibrary:OLNONE",
        title="Book of Names",
        author="Unknown Author",
        description=None,
        cover_url=None,
        source="openlibrary",
        external_id="OLNONE",
        source_url="https://openlibrary.org/works/OLNONE",
        genres=["Fantasy"],
        tags=["Fantasy"],
        metadata_available=True,
    )

    class _Provider:
        def embed(self, texts):
            return [[1.0, 0.0] for _ in texts]

    captured = {"ids": []}

    def fake_evaluation(query, preferences, candidates, ranked):
        captured["ids"] = [c.book_id for c in candidates]
        evaluations = {
            c.book_id: CandidateEvaluationOutput(book_id=c.book_id, suitability="strong")
            for c in candidates
        }
        rationales = {c.book_id: "Fits." for c in candidates}
        return evaluations, rationales, [c.book_id for c in candidates]

    monkeypatch.setattr(agentic_service, "external_search", lambda *a, **k: [unevidenced])
    monkeypatch.setattr(agentic_service, "get_embedding_provider", lambda: _Provider())
    monkeypatch.setattr(
        agentic_service, "run_evaluation_and_recommendation_crew", fake_evaluation
    )

    response = client.post(
        "/recommendations/search",
        headers=auth_headers,
        json={"query": "fantasy progression mysteries", "limit": 4},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["recommendations"] == []
    assert "openlibrary:OLNONE" not in captured["ids"]
