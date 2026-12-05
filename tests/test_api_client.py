import sys
from pathlib import Path

import pytest
import requests

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

import services.api_client as api  # noqa: E402


class _Resp:
    def __init__(self, status=200, payload=None, content=b"x"):
        self.status_code = status
        self._payload = payload or {}
        self.content = content

    @property
    def ok(self):
        return self.status_code < 400

    def json(self):
        return self._payload


def test_agentic_search_uses_long_timeout(monkeypatch):
    captured = {}

    def fake_request(**kwargs):
        captured.update(kwargs)
        return _Resp(200, {"recommendations": [], "mode": "agentic"})

    monkeypatch.setattr(api.requests, "request", fake_request)

    out = api.search_recommendations("tok", "q", limit=3)

    assert captured["timeout"] == 120
    assert captured["method"] == "POST"
    assert captured["url"].endswith("/recommendations/search")
    assert captured["headers"]["Authorization"] == "Bearer tok"
    assert captured["json"] == {"query": "q", "limit": 3}
    assert out["mode"] == "agentic"


def test_ordinary_request_keeps_default_timeout(monkeypatch):
    captured = {}

    def fake_request(**kwargs):
        captured.update(kwargs)
        return _Resp(200, {"ok": True})

    monkeypatch.setattr(api.requests, "request", fake_request)

    api.get_books("tok")

    assert captured["timeout"] == 15
    assert captured["url"].endswith("/books/")


def test_timeout_raises_accurate_timeout_message(monkeypatch):
    def fake_request(**kwargs):
        raise requests.ReadTimeout("slow")

    monkeypatch.setattr(api.requests, "request", fake_request)

    with pytest.raises(api.APIError) as exc:
        api.search_recommendations("tok", "q")

    message = str(exc.value)
    assert "took too long" in message
    assert "Cannot connect" not in message
    assert isinstance(exc.value.__cause__, requests.Timeout)


def test_connection_error_raises_connection_message(monkeypatch):
    def fake_request(**kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(api.requests, "request", fake_request)

    with pytest.raises(api.APIError) as exc:
        api.get_books("tok")

    assert "Cannot connect" in str(exc.value)
    assert isinstance(exc.value.__cause__, requests.ConnectionError)