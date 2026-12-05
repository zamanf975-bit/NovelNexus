"""Tests for frontend auth persistence across Streamlit sessions."""

import pathlib
import sys

import pytest

_FRONTEND = pathlib.Path(__file__).resolve().parents[1] / "frontend"
if str(_FRONTEND) not in sys.path:
    sys.path.insert(0, str(_FRONTEND))

from services import auth_store  # noqa: E402
from services.api_client import APIError  # noqa: E402


@pytest.fixture(autouse=True)
def _clear_store():
    auth_store._STORE.clear()
    yield
    auth_store._STORE.clear()


def test_create_and_restore_roundtrip():
    sid = auth_store.create_session("jwt-token-value")
    assert sid
    assert auth_store.restore_session(sid) == "jwt-token-value"


def test_session_id_does_not_contain_token():
    token = "super-secret-jwt"
    sid = auth_store.create_session(token)
    assert token not in sid
    assert sid != token


def test_restore_unknown_or_missing_returns_none():
    assert auth_store.restore_session(None) is None
    assert auth_store.restore_session("") is None
    assert auth_store.restore_session("does-not-exist") is None


def test_destroy_session_is_logout():
    sid = auth_store.create_session("jwt")
    auth_store.destroy_session(sid)
    assert auth_store.restore_session(sid) is None


def test_restore_token_valid_returns_user():
    sid = auth_store.create_session("jwt")
    token, user = auth_store.restore_token(sid, lambda t: {"id": 1})
    assert token == "jwt"
    assert user == {"id": 1}


def test_restore_token_expired_or_invalid_clears_session():
    sid = auth_store.create_session("expired-jwt")

    def _validator(_token):
        raise APIError("expired")

    token, user = auth_store.restore_token(sid, _validator)
    assert token is None
    assert user is None
    # Session is destroyed so a refresh cannot restore it again.
    assert auth_store.restore_session(sid) is None


def test_new_streamlit_session_restores_after_refresh():
    # "Session A" signs in (email/password or Google both call create_session).
    sid = auth_store.create_session("persisted-jwt")

    # Browser refresh => brand-new Streamlit session with only the URL sid.
    restored = auth_store.restore_session(sid)
    assert restored == "persisted-jwt"

    token, user = auth_store.restore_token(sid, lambda t: {"username": "u"})
    assert token == "persisted-jwt"
    assert user == {"username": "u"}


def test_both_auth_methods_share_persistence():
    # Email/password and Google both persist through the same store.
    email_sid = auth_store.create_session("email-jwt")
    google_sid = auth_store.create_session("google-jwt")
    assert auth_store.restore_session(email_sid) == "email-jwt"
    assert auth_store.restore_session(google_sid) == "google-jwt"


def test_logout_then_refresh_stays_logged_out():
    sid = auth_store.create_session("jwt")
    auth_store.destroy_session(sid)  # logout
    # Refresh: only sid would be in the URL, but it no longer resolves.
    assert auth_store.restore_session(sid) is None
    token, user = auth_store.restore_token(sid, lambda t: {"id": 1})
    assert token is None and user is None