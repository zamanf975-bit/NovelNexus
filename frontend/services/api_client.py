
import logging
import re
from urllib.parse import urlsplit

import requests

from config import API_BASE_URL
from backend.core.logging_config import configure_logging, get_logger


configure_logging()
logger = get_logger("novelnexus.frontend.api")

# Ordinary requests use a short timeout. The agentic recommendation endpoint can
# take 45-55s with local CrewAI + Ollama, so it gets a longer, explicit timeout.
DEFAULT_TIMEOUT = 15
AGENTIC_SEARCH_TIMEOUT = 120
AGENTIC_SEARCH_ENDPOINT = "/recommendations/search"


class APIError(Exception):
    """Raised when the NovelNexus backend returns an error."""


def _safe_endpoint(endpoint: str) -> str:
    """Return a path-only endpoint label, excluding query data and IDs."""
    try:
        path = urlsplit(endpoint).path or "/"
    except ValueError:
        return "<invalid-endpoint>"
    path = re.sub(r"/\d+(?=/|$)", "/{id}", path)
    return path[:160]


def request(method: str, endpoint: str, token: str | None = None, **kwargs):
    safe_endpoint = _safe_endpoint(endpoint)
    is_royalroad_import = safe_endpoint == "/books/import/royalroad"
    url = f"{API_BASE_URL}{endpoint}"

    headers = kwargs.pop("headers", {})

    if token:
        headers["Authorization"] = f"Bearer {token}"

    timeout = kwargs.pop("timeout", None)
    if timeout is None:
        timeout = (
            AGENTIC_SEARCH_TIMEOUT
            if safe_endpoint == AGENTIC_SEARCH_ENDPOINT
            else DEFAULT_TIMEOUT
        )

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            timeout=timeout,
            **kwargs,
        )
    except requests.Timeout as exc:
        logger.warning(
            "API timeout method=%s endpoint=%s error_type=%s timeout=%ss%s",
            method.upper(),
            safe_endpoint,
            type(exc).__name__,
            timeout,
            " operation=royalroad_import" if is_royalroad_import else "",
        )
        raise APIError(
            "The NovelNexus API took too long to respond. "
            "Agentic recommendations can take up to two minutes; please try again."
        ) from exc
    except requests.ConnectionError as exc:
        logger.warning(
            "API connection failure method=%s endpoint=%s error_type=%s%s",
            method.upper(),
            safe_endpoint,
            type(exc).__name__,
            " operation=royalroad_import" if is_royalroad_import else "",
        )
        raise APIError(
            "Cannot connect to NovelNexus API. "
            "Make sure the FastAPI backend is running."
        ) from exc
    except requests.RequestException as exc:
        logger.warning(
            "API request failure method=%s endpoint=%s error_type=%s%s",
            method.upper(),
            safe_endpoint,
            type(exc).__name__,
            " operation=royalroad_import" if is_royalroad_import else "",
        )
        raise APIError("NovelNexus API request failed.") from exc

    if not response.ok:
        logger.warning(
            "API request failed method=%s endpoint=%s status=%d%s",
            method.upper(),
            safe_endpoint,
            response.status_code,
            " operation=royalroad_import" if is_royalroad_import else "",
        )
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        raise APIError(str(detail))

    if response.status_code == 204 or not response.content:
        return None

    try:
        return response.json()
    except ValueError as exc:
        logger.exception(
            "API response decoding failed method=%s endpoint=%s status=%d",
            method.upper(),
            safe_endpoint,
            response.status_code,
        )
        raise APIError("NovelNexus API returned an invalid response.") from exc


def register_user(username: str, email: str, password: str):
    return request(
        "POST",
        "/auth/register",
        json={
            "username": username,
            "email": email,
            "password": password,
        },
    )


def login_user(email: str, password: str):
    return request(
        "POST",
        "/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )


def google_login(id_token: str):
    """Exchange a Google ID token for a NovelNexus JWT (verified server-side)."""
    return request(
        "POST",
        "/auth/google",
        json={"id_token": id_token},
    )


def google_session(code: str):
    """Exchange a one-time OAuth session code for the NovelNexus JWT."""
    return request(
        "POST",
        "/auth/google/session",
        json={"code": code},
    )


def get_current_user(token: str):
    return request("GET", "/auth/me", token=token)


def get_books(
    token: str | None = None,
    skip: int = 0,
    limit: int = 50,
    genre: str | None = None,
    q: str | None = None,
):
    params: dict = {"skip": skip, "limit": limit}
    if genre:
        params["genre"] = genre
    if q:
        params["q"] = q
    return request(
        "GET",
        "/books/",
        token=token,
        params=params,
    )


def get_recommendations(token: str, limit: int = 10):
    return request(
        "GET",
        "/recommendations/",
        token=token,
        params={"limit": limit},
    )


def search_recommendations(token: str, query: str, limit: int = 10):
    """Submit one natural-language catalog search; request bodies are not logged."""
    return request(
        "POST",
        "/recommendations/search",
        token=token,
        json={"query": query, "limit": limit},
    )


def get_book(token: str, book_id: int):
    return request(
        "GET",
        f"/books/{book_id}",
        token=token,
    )


def create_book(token: str, book_data: dict):
    return request(
        "POST",
        "/books/",
        token=token,
        json=book_data,
    )


def update_book_metadata(token: str, book_id: int, metadata: dict):
    return request(
        "PATCH",
        f"/books/{book_id}",
        token=token,
        json=metadata,
    )

def import_royalroad_book(token: str, url: str):
    return request(
        "POST",
        "/books/import/royalroad",
        token=token,
        json={"url": url},
    )


def get_library(token: str):
    return request("GET", "/library/", token=token)


def add_book_to_library(token: str, book_id: int, entry_data: dict | None = None):
    return request(
        "POST",
        f"/library/{book_id}",
        token=token,
        json=entry_data or {},
    )


def update_library_entry(token: str, book_id: int, entry_data: dict):
    return request(
        "PATCH",
        f"/library/{book_id}",
        token=token,
        json=entry_data,
    )


def remove_library_entry(token: str, book_id: int):
    return request("DELETE", f"/library/{book_id}", token=token)


def get_profile(token: str):
    return request("GET", "/profile/", token=token)


def update_profile(token: str, profile_data: dict):
    return request("PUT", "/profile/", token=token, json=profile_data)
