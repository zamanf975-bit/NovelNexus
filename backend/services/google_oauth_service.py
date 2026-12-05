"""Google OAuth 2.0 Authorization Code Flow helpers.

Supports a secure backend-mediated flow:
- ``build_authorization_url`` creates the Google consent URL with a CSRF state.
- ``exchange_authorization_code`` swaps the code for tokens at Google.
- A short-lived, single-use state store prevents CSRF and replay.
- A short-lived, single-use session store hands the NovelNexus JWT to the
  Streamlit frontend via an opaque one-time code (never the JWT in the URL).

The Google client secret is used only here (backend). No Google access token is
ever returned to the frontend.
"""

from __future__ import annotations

import secrets
import threading
import time
from urllib.parse import urlencode

import requests

from backend.core.logging_config import get_logger

logger = get_logger("novelnexus.backend.google_oauth")

_GOOGLE_AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
_GOOGLE_SCOPE = "openid email profile"

_STATE_TTL_SECONDS = 600
_SESSION_TTL_SECONDS = 120


class _ValueStore:
    def __init__(self, ttl_seconds: int):
        self._ttl = ttl_seconds
        self._data: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()

    def put(self, value: str) -> str:
        key = secrets.token_urlsafe(32)
        with self._lock:
            self._data[key] = (value, time.monotonic() + self._ttl)
        return key

    def consume(self, key: str) -> str | None:
        if not key:
            return None
        with self._lock:
            entry = self._data.pop(key, None)
            if entry is None:
                return None
            value, expiry = entry
            if expiry < time.monotonic():
                return None
            return value


_state_store = _ValueStore(_STATE_TTL_SECONDS)
_session_store = _ValueStore(_SESSION_TTL_SECONDS)


def create_state() -> str:
    return _state_store.put("ok")


def validate_state(state: str | None) -> bool:
    if not state:
        return False
    return _state_store.consume(state) is not None


def build_authorization_url(client_id: str, redirect_uri: str, state: str) -> str:
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": _GOOGLE_SCOPE,
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }
    return f"{_GOOGLE_AUTH_ENDPOINT}?{urlencode(params)}"


def _safe_error_code(response) -> str:
    """Return only Google's ``error`` field for safe logging.

    Never returns the response body, ``error_description``, or any credential.
    Falls back to ``"unknown"`` for malformed or unexpected payloads.
    """
    try:
        payload = response.json()
    except ValueError:
        return "unknown"
    if isinstance(payload, dict):
        code = payload.get("error")
        if isinstance(code, str) and code:
            return code
    return "unknown"


def exchange_authorization_code(
    code: str,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
) -> dict:
    """Exchange an authorization code for tokens. Raises ValueError on failure."""
    if not code:
        raise ValueError("Missing authorization code.")
    try:
        response = requests.post(
            _GOOGLE_TOKEN_ENDPOINT,
            data={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=15,
        )
    except requests.RequestException:
        logger.warning("Google token exchange request failed error_type=%s",
                       "network")
        raise ValueError("Could not reach Google to complete sign-in.")

    if not response.ok:
        logger.warning(
            "Google token exchange rejected status=%d error=%s",
            response.status_code,
            _safe_error_code(response),
        )
        raise ValueError("Authorization code was invalid or expired.")

    try:
        payload = response.json()
    except ValueError:
        raise ValueError("Invalid response from Google.")

    id_token = payload.get("id_token")
    if not id_token:
        raise ValueError("Google did not return an ID token.")
    return payload


def store_session(access_token: str) -> str:
    return _session_store.put(access_token)


def consume_session(code: str | None) -> str | None:
    return _session_store.consume(code)