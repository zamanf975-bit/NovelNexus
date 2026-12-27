"""Ephemeral external book discovery via the public Open Library search API.

This module performs read-only, unauthenticated searches against Open Library's
public JSON API. It never persists results and never uses API.SH or any paid
provider. Network failures degrade to an empty list so discovery cannot crash the
recommendation workflow.
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar
from dataclasses import dataclass, field

import requests

from backend.core.logging_config import get_logger

logger = get_logger("novelnexus.backend.external_book_source")

# One correlation ID per recommendation request, shared across services.
_request_id_var: ContextVar[str] = ContextVar("novelnexus_request_id", default="-")


def new_request_id() -> str:
    return uuid.uuid4().hex


def set_request_id(request_id: str) -> None:
    _request_id_var.set(request_id)


def get_request_id() -> str:
    return _request_id_var.get()

OPENLIBRARY_SEARCH_URL = "https://openlibrary.org/search.json"
OPENLIBRARY_WORK_URL = "https://openlibrary.org"
OPENLIBRARY_COVER_URL = "https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
DEFAULT_TIMEOUT_SECONDS = 15
MAX_RESULTS = 10
MAX_SUBJECTS = 5


@dataclass
class ExternalCandidate:
    """A temporary, non-persisted book discovered from an external source."""

    candidate_id: str
    title: str
    author: str | None
    description: str | None
    cover_url: str | None
    source: str
    external_id: str
    source_url: str
    genres: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    metadata_available: bool = False
    # Optional provenance for hybrid web discovery. All default to empty/None so
    # the Open Library path and existing callers are unaffected.
    source_domain: str | None = None
    discovery_provider: str | None = None
    metadata_provenance: str | None = None
    source_urls: list[str] = field(default_factory=list)
    # Each snippet is a dict matching SourceReviewEvidence fields
    # (review_id, source, text, reference_url). Kept transient; never persisted.
    review_snippets: list[dict] = field(default_factory=list)
    # Deep research fields (populated by Tavily Extract). All default to
    # empty/None so existing callers are unaffected.
    extracted_content: str | None = None
    premise: str | None = None
    protagonist: str | None = None
    publication_info: str | None = None
    evidence_urls: list[str] = field(default_factory=list)
    confidence_level: str = "low"  # low/medium/high
    verification_status: str = "unverified"  # unverified/verified/contested


def _normalize_subject(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _map_document(raw: object) -> ExternalCandidate | None:
    if not isinstance(raw, dict):
        return None
    key = raw.get("key")
    title = raw.get("title")
    if not isinstance(key, str) or not key.startswith("/works/"):
        return None
    if not isinstance(title, str) or not title.strip():
        return None

    external_id = key[len("/works/") :]
    authors = raw.get("author_name")
    author = None
    if isinstance(authors, list):
        for item in authors:
            if isinstance(item, str) and item.strip():
                author = item.strip()
                break

    description = _normalize_subject(raw.get("description"))
    cover_id = raw.get("cover_i")
    cover_url = None
    if isinstance(cover_id, int) and not isinstance(cover_id, bool):
        cover_url = OPENLIBRARY_COVER_URL.format(cover_id=cover_id)

    subjects = raw.get("subject")
    tags: list[str] = []
    if isinstance(subjects, list):
        for item in subjects[:MAX_SUBJECTS]:
            normalized = _normalize_subject(item)
            if normalized and normalized not in tags:
                tags.append(normalized)

    candidate_id = f"openlibrary:{external_id}"
    return ExternalCandidate(
        candidate_id=candidate_id,
        title=title.strip(),
        author=author,
        description=description,
        cover_url=cover_url,
        source="openlibrary",
        external_id=external_id,
        source_url=f"{OPENLIBRARY_WORK_URL}{key}",
        genres=[],
        tags=tags,
        metadata_available=bool(description or tags),
    )


def search_openlibrary(
    query: str,
    limit: int = 5,
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> list[ExternalCandidate]:
    """Return up to ``limit`` external candidates for ``query``.

    A single bounded request is made (no pagination loop, no retries). Any
    network or parsing failure returns an empty list.
    """
    if not query or not query.strip():
        logger.info(
            "External search request_id=%s stage=external_query results=0 reason=empty_query",
            get_request_id(),
        )
        return []
    bounded_limit = max(1, min(limit, MAX_RESULTS))
    try:
        response = requests.get(
            OPENLIBRARY_SEARCH_URL,
            params={
                "q": query.strip(),
                "limit": bounded_limit,
                "fields": "key,title,author_name,cover_i,subject,description",
            },
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning(
            "External book search unavailable source=openlibrary error_type=%s",
            type(exc).__name__,
        )
        logger.info(
            "External search request_id=%s stage=external_query results=0 reason=error",
            get_request_id(),
        )
        return []

    raw_documents = payload.get("docs") if isinstance(payload, dict) else None
    if not isinstance(raw_documents, list):
        return []

    candidates: list[ExternalCandidate] = []
    seen_ids: set[str] = set()
    for raw in raw_documents:
        candidate = _map_document(raw)
        if candidate is None or candidate.candidate_id in seen_ids:
            continue
        seen_ids.add(candidate.candidate_id)
        candidates.append(candidate)
        if len(candidates) >= bounded_limit:
            break
    logger.info(
        "External search request_id=%s stage=external_query results=%d query_chars=%d",
        get_request_id(),
        len(candidates),
        len(query.strip()),
    )
    return candidates


def search_openlibrary_many(
    queries: list[str],
    limit: int = 5,
    *,
    max_queries: int = 3,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> list[ExternalCandidate]:
    """Run several concise catalog queries and merge/dedupe by work ID.

    Each query is bounded; individual failures or empty results do not stop the
    others. Results are deduplicated across queries by ``candidate_id`` and the
    combined list is capped at ``limit``.
    """
    combined: list[ExternalCandidate] = []
    seen_ids: set[str] = set()
    for query in [q for q in queries if q and q.strip()][:max_queries]:
        for candidate in search_openlibrary(query, limit, timeout=timeout):
            if candidate.candidate_id in seen_ids:
                continue
            seen_ids.add(candidate.candidate_id)
            combined.append(candidate)
            if len(combined) >= limit:
                logger.info(
                    "External search request_id=%s stage=external_many queries=%d results=%d",
                    get_request_id(),
                    len([q for q in queries if q and q.strip()][:max_queries]),
                    len(combined),
                )
                return combined
    logger.info(
        "External search request_id=%s stage=external_many queries=%d results=%d",
        get_request_id(),
        len([q for q in queries if q and q.strip()][:max_queries]),
        len(combined),
    )
    return combined


# Backwards-friendly alias used by the discovery tool.
search_external_catalog = search_openlibrary_many