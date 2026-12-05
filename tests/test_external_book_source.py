import requests

from backend.services import external_book_source as ext


class _Resp:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


def _patch(monkeypatch, response):
    monkeypatch.setattr(ext.requests, "get", lambda *a, **k: response)


def test_successful_external_search(monkeypatch):
    _patch(
        monkeypatch,
        _Resp(
            {
                "docs": [
                    {
                        "key": "/works/OL1W",
                        "title": "Book One",
                        "author_name": ["Author A"],
                        "cover_i": 123,
                        "subject": ["Fantasy", "Adventure"],
                    }
                ]
            }
        ),
    )
    results = ext.search_openlibrary("epic fantasy", limit=3)
    assert len(results) == 1
    candidate = results[0]
    assert candidate.candidate_id == "openlibrary:OL1W"
    assert candidate.source == "openlibrary"
    assert candidate.source_url == "https://openlibrary.org/works/OL1W"
    assert candidate.cover_url == "https://covers.openlibrary.org/b/id/123-L.jpg"
    assert candidate.tags == ["Fantasy", "Adventure"]
    assert candidate.metadata_available is True


def test_empty_results(monkeypatch):
    _patch(monkeypatch, _Resp({"docs": []}))
    assert ext.search_openlibrary("nothing") == []


def test_malformed_results_are_skipped(monkeypatch):
    _patch(
        monkeypatch,
        _Resp({"docs": [{"title": "no key"}, {"key": "/bad/1", "title": "x"}, {"key": "/works/OL2W", "title": "ok"}]}),
    )
    results = ext.search_openlibrary("q")
    assert [c.candidate_id for c in results] == ["openlibrary:OL2W"]


def test_missing_metadata(monkeypatch):
    _patch(monkeypatch, _Resp({"docs": [{"key": "/works/OL3W", "title": "Bare"}]}))
    candidate = ext.search_openlibrary("q")[0]
    assert candidate.description is None
    assert candidate.cover_url is None
    assert candidate.metadata_available is False


def test_http_timeout(monkeypatch):
    def boom(*a, **k):
        raise requests.Timeout("slow")

    monkeypatch.setattr(ext.requests, "get", boom)
    assert ext.search_openlibrary("q") == []


def test_source_unavailable(monkeypatch):
    _patch(monkeypatch, _Resp({}, status=503))
    assert ext.search_openlibrary("q") == []


def test_pagination_limit(monkeypatch):
    docs = [{"key": f"/works/OL{i}W", "title": f"T{i}"} for i in range(20)]
    _patch(monkeypatch, _Resp({"docs": docs}))
    results = ext.search_openlibrary("q", limit=4)
    assert len(results) == 4


def test_duplicate_source_ids_deduped(monkeypatch):
    _patch(
        monkeypatch,
        _Resp(
            {
                "docs": [
                    {"key": "/works/OL9W", "title": "Dup"},
                    {"key": "/works/OL9W", "title": "Dup"},
                ]
            }
        ),
    )
    assert len(ext.search_openlibrary("q")) == 1

# ---------------------------------------------------------------------------
# Multi-query external search
# ---------------------------------------------------------------------------


def _cand(cid):
    return ext.ExternalCandidate(
        candidate_id=cid,
        title="T",
        author="A",
        description=None,
        cover_url=None,
        source="openlibrary",
        external_id=cid.split(":")[-1],
        source_url="https://openlibrary.org/works/" + cid.split(":")[-1],
    )


def test_many_runs_multiple_queries_within_bound(monkeypatch):
    seen = []

    def fake(query, limit, **kwargs):
        seen.append(query)
        return []

    monkeypatch.setattr(ext, "search_openlibrary", fake)
    ext.search_openlibrary_many(["one two", "three four", "five six", "seven eight"], 5, max_queries=3)
    assert len(seen) == 3


def test_many_dedupes_across_queries(monkeypatch):
    monkeypatch.setattr(
        ext, "search_openlibrary", lambda query, limit, **kwargs: [_cand("openlibrary:OL1W")]
    )
    combined = ext.search_openlibrary_many(["a b", "c d"], 5)
    assert [c.candidate_id for c in combined] == ["openlibrary:OL1W"]


def test_many_empty_query_does_not_block_others(monkeypatch):
    def fake(query, limit, **kwargs):
        return [] if query == "empty" else [_cand("openlibrary:OL2W")]

    monkeypatch.setattr(ext, "search_openlibrary", fake)
    combined = ext.search_openlibrary_many(["empty", "full term"], 5)
    assert [c.candidate_id for c in combined] == ["openlibrary:OL2W"]
