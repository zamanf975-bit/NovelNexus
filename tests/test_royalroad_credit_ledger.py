import json
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

from backend.services import royalroad_evidence_service as rrs
from backend.services.credit_ledger import CreditLedger


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"status {self.status_code}")

    def json(self):
        return self._payload


def _book():
    from types import SimpleNamespace

    return SimpleNamespace(source="royalroad", external_id="21220")


def _configure(monkeypatch, tmp_path, limit):
    rrs.clear_cache()
    monkeypatch.setattr(rrs.settings, "royalroad_evidence_enabled", True)
    monkeypatch.setattr(rrs.settings, "royalroad_api_key", "test-key")
    monkeypatch.setattr(
        rrs.settings, "royalroad_evidence_base_url", "https://api.api.sh"
    )
    monkeypatch.setattr(
        rrs.settings, "royalroad_credit_ledger_path", str(tmp_path / "ledger.json")
    )
    monkeypatch.setattr(rrs.settings, "royalroad_monthly_credit_limit", limit)


def _install_get(monkeypatch, calls, handler):
    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append({"url": url, "params": params, "timeout": timeout})
        return handler(url, params)

    monkeypatch.setattr(rrs.requests, "get", fake_get)


def _ok_handler(url, params):
    if "/fiction" in url:
        return FakeResponse(
            {
                "id": 21220,
                "url": "https://www.royalroad.com/fiction/21220",
                "scores": {"overall": 4.8},
                "stats": {"ratings": 100},
            }
        )
    return FakeResponse({"id": 21220, "reviews": [{"id": 1, "text": "ok"}]})


# --- CreditLedger unit tests -------------------------------------------------


def test_monthly_limit_enforcement(tmp_path):
    ledger = CreditLedger(tmp_path / "l.json", limit=3)
    assert [ledger.reserve() for _ in range(5)] == [True, True, True, False, False]
    assert ledger.used == 3


def test_month_rollover_resets_usage(tmp_path):
    months = ["2026-01"]
    ledger = CreditLedger(
        tmp_path / "l.json", limit=5, month_provider=lambda: months[0]
    )
    assert ledger.reserve() and ledger.reserve()
    assert ledger.used == 2

    months[0] = "2026-02"
    # A new month starts fresh even though the file holds January usage.
    assert ledger.used == 0
    assert ledger.reserve()
    assert ledger.used == 1


def test_persistence_across_restart(tmp_path):
    path = tmp_path / "l.json"
    first = CreditLedger(path, limit=10)
    first.reserve()
    first.reserve()
    first.reserve()

    # Simulate a backend restart: a brand-new ledger reads the same file.
    second = CreditLedger(path, limit=10)
    assert second.used == 3
    assert second.reserve()
    assert second.used == 4


def test_concurrent_reservations_never_exceed_limit(tmp_path):
    ledger = CreditLedger(tmp_path / "l.json", limit=10)

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(lambda _: ledger.reserve(), range(50)))

    assert sum(results) == 10
    assert ledger.used == 10


def test_ledger_stores_only_request_metadata(tmp_path):
    path = tmp_path / "l.json"
    ledger = CreditLedger(path, limit=5)
    ledger.reserve()

    data = json.loads(path.read_text(encoding="utf-8"))
    assert set(data.keys()) == {"month", "credits_used"}
    assert isinstance(data["credits_used"], int)


def test_persist_failure_fails_closed(tmp_path):
    ledger = CreditLedger(tmp_path / "l.json", limit=5)

    def boom(*args, **kwargs):
        raise OSError("disk full")

    ledger._persist = boom  # type: ignore[assignment]

    assert ledger.reserve() is False
    assert ledger.used == 0


def test_corrupt_ledger_fails_closed(tmp_path):
    path = tmp_path / "l.json"
    path.write_text("not valid json", encoding="utf-8")

    ledger = CreditLedger(path, limit=5)

    assert ledger.used == 5
    assert ledger.reserve() is False


def test_unreadable_ledger_fails_closed(tmp_path):
    # A directory at the ledger path makes read_text raise OSError (fail closed).
    path = tmp_path / "l.json"
    path.mkdir()

    ledger = CreditLedger(path, limit=5)

    assert ledger.used == 5
    assert ledger.reserve() is False


# --- Adapter integration with the ledger ------------------------------------


def test_timeout_counts_credit_and_does_not_retry(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, limit=100)
    calls = []

    def handler(url, params):
        raise requests.Timeout("slow")

    _install_get(monkeypatch, calls, handler)

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []
    # Two requests attempted, each reserved a credit; no retry.
    assert len(calls) == 2
    ledger = CreditLedger(tmp_path / "ledger.json", limit=100)
    assert ledger.used == 2


def test_credit_limit_skips_requests_when_exhausted(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, limit=1)
    calls = []
    _install_get(monkeypatch, calls, _ok_handler)

    evidence = rrs.fetch_candidate_evidence(_book())

    # Only the fiction request was made; the reviews request was skipped.
    assert len(calls) == 1
    assert "/fiction" in calls[0]["url"]
    assert len(evidence.ratings) == 1
    assert evidence.reviews == []
    ledger = CreditLedger(tmp_path / "ledger.json", limit=1)
    assert ledger.used == 1


def test_below_limit_allows_both_requests(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, limit=2)
    calls = []
    _install_get(monkeypatch, calls, _ok_handler)

    evidence = rrs.fetch_candidate_evidence(_book())

    assert len(calls) == 2
    assert len(evidence.ratings) == 1
    assert len(evidence.reviews) == 1


def test_cache_prevents_credit_spend_on_repeat(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path, limit=100)
    calls = []
    _install_get(monkeypatch, calls, _ok_handler)

    rrs.fetch_candidate_evidence(_book())
    rrs.fetch_candidate_evidence(_book())

    # Second call served from the 24h cache: no new requests, no new credits.
    assert len(calls) == 2
    ledger = CreditLedger(tmp_path / "ledger.json", limit=100)
    assert ledger.used == 2