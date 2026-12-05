"""Google OAuth 2.0 Authorization Code Flow tests (all mocked, no network)."""

from urllib.parse import parse_qs, urlparse

import pytest
from unittest.mock import patch

import backend.api.auth as auth_api
import backend.services.google_oauth_service as oauth
from backend.core.config import settings


def test_build_authorization_url():
    url = oauth.build_authorization_url("cid", "https://app/cb", "state-xyz")
    parsed = urlparse(url)
    assert parsed.netloc == "accounts.google.com"
    q = parse_qs(parsed.query)
    assert q["client_id"] == ["cid"]
    assert q["redirect_uri"] == ["https://app/cb"]
    assert q["response_type"] == ["code"]
    assert q["state"] == ["state-xyz"]
    assert "scope" in q


def test_state_single_use_and_validation():
    state = oauth.create_state()
    assert oauth.validate_state(state) is True
    # Replay is rejected (single-use).
    assert oauth.validate_state(state) is False
    assert oauth.validate_state("bogus") is False
    assert oauth.validate_state(None) is False


def test_exchange_code_success(monkeypatch):
    class _Resp:
        ok = True
        status_code = 200

        @staticmethod
        def json():
            return {"id_token": "the-id-token"}

    monkeypatch.setattr(oauth.requests, "post", lambda *a, **k: _Resp())
    tokens = oauth.exchange_authorization_code("code", "cid", "secret", "https://app/cb")
    assert tokens["id_token"] == "the-id-token"


def test_exchange_code_invalid(monkeypatch):
    class _Resp:
        ok = False
        status_code = 400

        @staticmethod
        def json():
            return {}

    monkeypatch.setattr(oauth.requests, "post", lambda *a, **k: _Resp())
    with pytest.raises(ValueError):
        oauth.exchange_authorization_code("bad", "cid", "secret", "https://app/cb")


def test_exchange_code_network_error(monkeypatch):
    def _raise(*a, **k):
        raise oauth.requests.RequestException("boom")

    monkeypatch.setattr(oauth.requests, "post", _raise)
    with pytest.raises(ValueError):
        oauth.exchange_authorization_code("code", "cid", "secret", "https://app/cb")


class _FakeResponse:
    def __init__(self, status_code, payload=None, json_error=False):
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._payload = payload
        self._json_error = json_error

    def json(self):
        if self._json_error:
            raise ValueError("not json")
        return self._payload


def test_token_error_logs_only_status_and_error_code(monkeypatch, caplog):
    import logging

    response = _FakeResponse(
        400,
        {
            "error": "invalid_grant",
            "error_description": "Sensitive description that must not be logged",
        },
    )
    monkeypatch.setattr(oauth.requests, "post", lambda *a, **k: response)

    with caplog.at_level(logging.WARNING, logger="novelnexus.backend.google_oauth"):
        with pytest.raises(ValueError):
            oauth.exchange_authorization_code(
                "auth-code", "cid", "client-secret", "https://app/cb"
            )

    text = "\n".join(record.getMessage() for record in caplog.records)
    assert "status=400" in text
    assert "error=invalid_grant" in text
    assert "error_description" not in text
    assert "Sensitive description" not in text
    assert "client-secret" not in text
    assert "auth-code" not in text


def test_token_error_logs_unknown_for_malformed_json(monkeypatch, caplog):
    import logging

    response = _FakeResponse(400, json_error=True)
    monkeypatch.setattr(oauth.requests, "post", lambda *a, **k: response)

    with caplog.at_level(logging.WARNING, logger="novelnexus.backend.google_oauth"):
        with pytest.raises(ValueError):
            oauth.exchange_authorization_code(
                "auth-code", "cid", "client-secret", "https://app/cb"
            )

    text = "\n".join(record.getMessage() for record in caplog.records)
    assert "status=400" in text
    assert "error=unknown" in text
    assert "auth-code" not in text
    assert "client-secret" not in text


def test_token_error_logs_unknown_for_missing_error_field(monkeypatch, caplog):
    import logging

    response = _FakeResponse(400, {"unexpected": "value"})
    monkeypatch.setattr(oauth.requests, "post", lambda *a, **k: response)

    with caplog.at_level(logging.WARNING, logger="novelnexus.backend.google_oauth"):
        with pytest.raises(ValueError):
            oauth.exchange_authorization_code(
                "auth-code", "cid", "client-secret", "https://app/cb"
            )

    text = "\n".join(record.getMessage() for record in caplog.records)
    assert "status=400" in text
    assert "error=unknown" in text


def _claims(**overrides):
    base = {
        "sub": "google-sub-999",
        "email": "oauth.user@example.test",
        "email_verified": True,
        "name": "OAuth User",
        "iss": "https://accounts.google.com",
    }
    base.update(overrides)
    return base


def test_authorize_redirects_to_google(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    response = client.get("/auth/google/authorize", follow_redirects=False)
    assert response.status_code == 302
    assert "accounts.google.com" in response.headers["location"]
    assert "g_oauth_state" in response.cookies


def _authorize_state(client):
    resp = client.get("/auth/google/authorize", follow_redirects=False)
    from urllib.parse import parse_qs, urlparse

    return parse_qs(urlparse(resp.headers["location"]).query)["state"][0]


def test_callback_success_issues_jwt_and_session(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    monkeypatch.setattr(oauth, "validate_state", lambda s: True)
    monkeypatch.setattr(
        oauth, "exchange_authorization_code", lambda *a, **k: {"id_token": "idtok"}
    )
    monkeypatch.setattr(auth_api, "verify_google_id_token", lambda t, c: _claims())

    state = _authorize_state(client)
    callback = client.get(
        f"/auth/google/callback?code=abc&state={state}",
        follow_redirects=False,
    )
    assert callback.status_code == 302
    assert "sess=" in callback.headers["location"]

    # Exchange the one-time session code for the JWT.
    from urllib.parse import parse_qs, urlparse

    sess = parse_qs(urlparse(callback.headers["location"]).query)["sess"][0]
    session = client.post("/auth/google/session", json={"code": sess})
    assert session.status_code == 200
    token = session.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "oauth.user@example.test"

    # Session code is single-use.
    assert client.post("/auth/google/session", json={"code": sess}).status_code == 401


def test_callback_rejects_state_mismatch(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    client.get("/auth/google/authorize", follow_redirects=False)
    response = client.get(
        "/auth/google/callback?code=abc&state=wrong",
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "gauth_error=state" in response.headers["location"]


def test_callback_invalid_code_redirects_with_error(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    monkeypatch.setattr(oauth, "validate_state", lambda s: True)

    def _raise(*a, **k):
        raise ValueError("bad code")

    monkeypatch.setattr(oauth, "exchange_authorization_code", _raise)
    state = _authorize_state(client)
    response = client.get(
        f"/auth/google/callback?code=abc&state={state}", follow_redirects=False
    )
    assert response.status_code == 302
    assert "gauth_error=invalid" in response.headers["location"]


def test_callback_new_user_created(client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    monkeypatch.setattr(oauth, "validate_state", lambda s: True)
    monkeypatch.setattr(
        oauth, "exchange_authorization_code", lambda *a, **k: {"id_token": "idtok"}
    )
    monkeypatch.setattr(auth_api, "verify_google_id_token", lambda t, c: _claims())
    state = _authorize_state(client)
    client.get(f"/auth/google/callback?code=abc&state={state}", follow_redirects=False)

    # A second callback with the same Google sub logs into the same account.
    state2 = _authorize_state(client)
    cb2 = client.get(
        f"/auth/google/callback?code=abc&state={state2}", follow_redirects=False
    )
    from urllib.parse import parse_qs, urlparse

    sess = parse_qs(urlparse(cb2.headers["location"]).query)["sess"][0]
    token = client.post("/auth/google/session", json={"code": sess}).json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200


def test_callback_protects_existing_password_account(client, monkeypatch):
    # Existing password account owns the email.
    client.post(
        "/auth/register",
        json={
            "username": "oauth_existing",
            "email": "oauth.user@example.test",
            "password": "correct-horse-battery",
        },
    )
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    monkeypatch.setattr(oauth, "validate_state", lambda s: True)
    monkeypatch.setattr(
        oauth, "exchange_authorization_code", lambda *a, **k: {"id_token": "idtok"}
    )
    monkeypatch.setattr(auth_api, "verify_google_id_token", lambda t, c: _claims())
    state = _authorize_state(client)
    response = client.get(
        f"/auth/google/callback?code=abc&state={state}", follow_redirects=False
    )
    # No auto-link; user is redirected with an error.
    assert "gauth_error=invalid" in response.headers["location"]

    # Original password login still works.
    login = client.post(
        "/auth/login",
        json={"email": "oauth.user@example.test", "password": "correct-horse-battery"},
    )
    assert login.status_code == 200


def test_email_password_login_still_works(client, registered_user):
    response = client.post(
        "/auth/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )
    assert response.status_code == 200


def test_redirect_uri_used_consistently(client, monkeypatch):
    """Authorize URL and callback exchange must share one redirect URI whose
    host matches the frontend API base (so the state cookie is returned)."""
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    captured = {}

    def _exchange(code, cid, secret, redirect_uri):
        captured["redirect_uri"] = redirect_uri
        return {"id_token": "idtok"}

    monkeypatch.setattr(oauth, "validate_state", lambda s: True)
    monkeypatch.setattr(oauth, "exchange_authorization_code", _exchange)
    monkeypatch.setattr(auth_api, "verify_google_id_token", lambda t, c: _claims())

    authz = client.get("/auth/google/authorize", follow_redirects=False)
    query = parse_qs(urlparse(authz.headers["location"]).query)
    assert query["redirect_uri"][0] == settings.google_redirect_uri

    state = query["state"][0]
    client.get(
        f"/auth/google/callback?code=abc&state={state}", follow_redirects=False
    )
    assert captured["redirect_uri"] == settings.google_redirect_uri

    # Must be the 127.0.0.1 callback (matches the frontend API base host).
    assert settings.google_redirect_uri == "http://127.0.0.1:8000/auth/google/callback"