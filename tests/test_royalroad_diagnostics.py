import logging

import pytest
import requests

from backend.services import royalroad_evidence_service as rrs
from backend.services.credit_ledger import CreditLedger

LOGGER_NAME = "novelnexus.backend.royalroad_evidence"


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload


def _book():
    from types import SimpleNamespace

    return SimpleNamespace(source="royalroad", external_id="21220")


@pytest.fixture(autouse=True)
def _state(monkeypatch, tmp_path):
    rrs.clear_cache()
    monkeypatch.setattr(rrs.settings, "royalroad_evidence_enabled", True)
    monkeypatch.setattr(rrs.settings, "royalroad_api_key", "real-key-123")
    monkeypatch.setattr(
        rrs.settings, "royalroad_evidence_base_url", "https://api.api.sh"
    )
    monkeypatch.setattr(
        rrs.settings, "royalroad_credit_ledger_path", str(tmp_path / "ledger.json")
    )
    monkeypatch.setattr(rrs.settings, "royalroad_monthly_credit_limit", 1000)
    yield
    rrs.clear_cache()


def _install(monkeypatch, calls, handler):
    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append(url)
        return handler(url, params)

    monkeypatch.setattr(rrs.requests, "get", fake_get)


# --- placeholder key handling ------------------------------------------------


@pytest.mark.parametrize(
    "key",
    [
        "",
        "   ",
        "your-own-api-sh-key",
        "YOUR-OWN-API-SH-KEY",
        "changeme",
        "ChangeMe",
        "replace-with-your-key",
        "REPLACE-WITH-x",
    ],
)
def test_placeholder_keys_are_rejected(monkeypatch, key):
    assert rrs.is_placeholder_key(key) is True


@pytest.mark.parametrize(
    "key", ["ash_live_abc123", "abc-changeme-123", "my-replace-with-list"]
)
def test_legitimate_keys_with_similar_substrings_are_allowed(key):
    # A real key is not rejected merely for containing a placeholder substring.
    assert rrs.is_placeholder_key(key) is False


@pytest.mark.parametrize("key", ["your-own-api-sh-key", "changeme", "replace-with-x"])
def test_placeholder_key_makes_zero_requests_and_reservations(monkeypatch, key):
    monkeypatch.setattr(rrs.settings, "royalroad_api_key", key)
    calls = []
    _install(monkeypatch, calls, lambda url, params: FakeResponse(200, {}))

    evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []
    assert calls == []
    ledger = CreditLedger(rrs.settings.royalroad_credit_ledger_path, 1000)
    assert ledger.used == 0


# --- HTTP status diagnostics -------------------------------------------------


@pytest.mark.parametrize("status", [401, 403, 402])
def test_http_error_status_and_message_are_logged(monkeypatch, caplog, status):
    calls = []
    _install(
        monkeypatch,
        calls,
        lambda url, params: FakeResponse(
            status, {"success": False, "error": "Invalid API key"}
        ),
    )

    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []
    # No automatic retry: exactly one fiction + one reviews request.
    assert len(calls) == 2
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert f"status={status}" in logged
    assert "Invalid API key" in logged
    # Two credits reserved (one per attempted request); not refunded.
    ledger = CreditLedger(rrs.settings.royalroad_credit_ledger_path, 1000)
    assert ledger.used == 2


def test_provider_message_is_sanitized_and_truncated(monkeypatch, caplog):
    long_error = "E" * 500
    calls = []
    _install(
        monkeypatch,
        calls,
        lambda url, params: FakeResponse(
            401, {"success": False, "error": long_error}
        ),
    )

    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        rrs.fetch_candidate_evidence(_book())

    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "status=401" in logged
    assert "E" * 200 in logged
    assert "E" * 201 not in logged


def test_provider_message_whitespace_is_collapsed(monkeypatch, caplog):
    calls = []
    _install(
        monkeypatch,
        calls,
        lambda url, params: FakeResponse(
            403, {"success": False, "error": "bad\n\t key   here"}
        ),
    )

    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        rrs.fetch_candidate_evidence(_book())

    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "bad key here" in logged


def test_error_does_not_log_full_body_or_key(monkeypatch, caplog):
    secretish = "super-secret-body-value"
    calls = []
    _install(
        monkeypatch,
        calls,
        lambda url, params: FakeResponse(
            401,
            {"success": False, "error": "nope", "debug": secretish, "key": "ash_live_x"},
        ),
    )

    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        rrs.fetch_candidate_evidence(_book())

    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert secretish not in logged
    assert "ash_live_x" not in logged


def test_timeout_still_graceful_without_status(monkeypatch, caplog):
    calls = []

    def handler(url, params):
        raise requests.Timeout("slow")

    _install(monkeypatch, calls, handler)

    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        evidence = rrs.fetch_candidate_evidence(_book())

    assert evidence.ratings == [] and evidence.reviews == []
    assert len(calls) == 2  # no retry
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "error_type=Timeout" in logged