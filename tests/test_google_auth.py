"""Google Sign-In tests.

Google token verification is mocked (no network, no real credentials). These
cover endpoint behavior, account creation/linking safety, and token validation.
"""

import pytest

import backend.api.auth as auth_api
import backend.services.google_auth_service as gsvc


def _claims(**overrides):
    base = {
        "sub": "google-sub-123",
        "email": "google.reader@example.test",
        "email_verified": True,
        "name": "Google Reader",
        "iss": "https://accounts.google.com",
    }
    base.update(overrides)
    return base


def test_google_login_creates_new_user(client, monkeypatch):
    monkeypatch.setattr(auth_api, "verify_google_id_token", lambda t, c: _claims())

    response = client.post("/auth/google", json={"id_token": "valid-token"})
    assert response.status_code == 200
    token = response.json()["access_token"]
    assert token

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "google.reader@example.test"


def test_google_login_existing_google_user_no_duplicate(client, monkeypatch):
    monkeypatch.setattr(auth_api, "verify_google_id_token", lambda t, c: _claims())

    first = client.post("/auth/google", json={"id_token": "token-one-1111"})
    second = client.post("/auth/google", json={"id_token": "token-two-2222"})
    assert first.status_code == 200 and second.status_code == 200

    me1 = client.get("/auth/me", headers={"Authorization": f"Bearer {first.json()['access_token']}"})
    me2 = client.get("/auth/me", headers={"Authorization": f"Bearer {second.json()['access_token']}"})
    assert me1.json()["id"] == me2.json()["id"]


def test_google_login_rejects_email_collision_without_auto_link(client, monkeypatch):
    # Existing password account owns the email.
    client.post(
        "/auth/register",
        json={
            "username": "existing_reader",
            "email": "google.reader@example.test",
            "password": "correct-horse-battery",
        },
    )
    monkeypatch.setattr(auth_api, "verify_google_id_token", lambda t, c: _claims())

    response = client.post("/auth/google", json={"id_token": "valid-token"})
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]

    # The original password account still works and was not modified.
    login = client.post(
        "/auth/login",
        json={"email": "google.reader@example.test", "password": "correct-horse-battery"},
    )
    assert login.status_code == 200


@pytest.mark.parametrize(
    "message",
    [
        "Invalid Google ID token.",
        "Your Google sign-in expired. Please try again.",
        "Google sign-in was not issued for this application.",
        "Invalid Google sign-in issuer.",
        "Invalid Google sign-in signature.",
    ],
)
def test_google_login_rejects_verification_failures(client, monkeypatch, message):
    def _raise(token, client_id):
        raise ValueError(message)

    monkeypatch.setattr(auth_api, "verify_google_id_token", _raise)
    response = client.post("/auth/google", json={"id_token": "bad-token-value"})
    assert response.status_code == 401
    assert response.json()["detail"] == message


def test_google_login_rejects_unverified_email(client, monkeypatch):
    monkeypatch.setattr(
        auth_api, "verify_google_id_token", lambda t, c: _claims(email_verified=False)
    )
    response = client.post("/auth/google", json={"id_token": "valid-token"})
    assert response.status_code == 409


def test_email_password_login_still_works(client, registered_user):
    response = client.post(
        "/auth/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_logout_is_client_side(client):
    # There is no server-side logout endpoint; clients drop the JWT locally.
    assert client.post("/auth/logout").status_code in {404, 405}


# --- verify_google_id_token unit tests (JWKS/decode mocked) ---

class _FakeKey:
    key = object()


class _FakeJWKClient:
    def __init__(self, url):
        pass

    def get_signing_key_from_jwt(self, token):
        return _FakeKey()


def test_verify_valid_token(monkeypatch):
    monkeypatch.setattr(gsvc.jwt, "PyJWKClient", _FakeJWKClient)
    monkeypatch.setattr(gsvc.jwt, "decode", lambda *a, **k: _claims())
    assert gsvc.verify_google_id_token("tok", "client-id")["sub"] == "google-sub-123"


def test_verify_expired_token(monkeypatch):
    import jwt as pyjwt

    monkeypatch.setattr(gsvc.jwt, "PyJWKClient", _FakeJWKClient)

    def _raise(*a, **k):
        raise pyjwt.ExpiredSignatureError("expired")

    monkeypatch.setattr(gsvc.jwt, "decode", _raise)
    with pytest.raises(ValueError):
        gsvc.verify_google_id_token("tok", "client-id")


def test_verify_wrong_audience(monkeypatch):
    import jwt as pyjwt

    monkeypatch.setattr(gsvc.jwt, "PyJWKClient", _FakeJWKClient)

    def _raise(*a, **k):
        raise pyjwt.InvalidAudienceError("bad aud")

    monkeypatch.setattr(gsvc.jwt, "decode", _raise)
    with pytest.raises(ValueError):
        gsvc.verify_google_id_token("tok", "client-id")


def test_verify_bad_issuer_claim(monkeypatch):
    monkeypatch.setattr(gsvc.jwt, "PyJWKClient", _FakeJWKClient)
    monkeypatch.setattr(
        gsvc.jwt, "decode", lambda *a, **k: _claims(iss="https://evil.example")
    )
    with pytest.raises(ValueError):
        gsvc.verify_google_id_token("tok", "client-id")


def test_verify_unverified_email_claim(monkeypatch):
    monkeypatch.setattr(gsvc.jwt, "PyJWKClient", _FakeJWKClient)
    monkeypatch.setattr(
        gsvc.jwt, "decode", lambda *a, **k: _claims(email_verified=False)
    )
    with pytest.raises(ValueError):
        gsvc.verify_google_id_token("tok", "client-id")


def test_verify_requires_client_id():
    with pytest.raises(ValueError):
        gsvc.verify_google_id_token("tok", "")
