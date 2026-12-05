"""Persist Streamlit authentication across browser refreshes.

Streamlit keeps ``st.session_state`` per browser session and recreates it on a
page refresh, so a token stored only there is lost. The browser never calls the
NovelNexus API directly (the Streamlit server proxies requests), so an HttpOnly
cookie on the API cannot be used to carry the token back.

Instead the JWT is kept in a per-process store keyed by an opaque, single-use
session id. Only that opaque id is placed in the URL (via ``st.query_params``);
the JWT itself is never written to the URL, logs, or storage. The store lives in
memory, so a Streamlit restart simply requires signing in again.
"""

from __future__ import annotations

import secrets
import threading

from services.api_client import APIError

_STORE: dict[str, str] = {}
_LOCK = threading.Lock()


def create_session(token: str) -> str:
    """Store ``token`` under a new opaque session id and return that id."""
    sid = secrets.token_urlsafe(32)
    with _LOCK:
        _STORE[sid] = token
    return sid


def restore_session(sid: str | None) -> str | None:
    """Return the token for ``sid`` if it exists, else ``None``."""
    if not sid:
        return None
    with _LOCK:
        return _STORE.get(sid)


def destroy_session(sid: str | None) -> None:
    """Forget the token for ``sid`` (logout / invalid token)."""
    if not sid:
        return
    with _LOCK:
        _STORE.pop(sid, None)


def restore_token(sid: str | None, validator) -> tuple[str | None, object | None]:
    """Restore and validate a session.

    Returns ``(token, user)`` on success. If the session is unknown or the
    token is expired/invalid (``validator`` raises ``APIError``), the session is
    destroyed and ``(None, None)`` is returned so the caller can clear it.
    """
    token = restore_session(sid)
    if not token:
        return None, None
    try:
        user = validator(token)
    except APIError:
        destroy_session(sid)
        return None, None
    return token, user