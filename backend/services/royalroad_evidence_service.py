"""Optional Royal Road rating and review evidence via the API.SH provider.

FREE TIER ONLY. This adapter is disabled by default and only runs when both the
feature flag is enabled and a non-empty API key is configured. It never performs
paid actions (no billing, top-ups, subscriptions, retries, or fallback paid
providers).

Cost protection: at most one fiction request and one reviews request are made
per Royal Road fiction ID per 24-hour cache lifetime. Reviews are read from page
1 only. Failed requests are never retried, and empty results are cached so
unavailable data is not requested repeatedly. A single uncached candidate can
therefore cost at most two credits (one per request).
"""

from __future__ import annotations

import re
import threading
import time

import requests
from pydantic import ValidationError

from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.schemas.evaluation import (
    CandidateEvaluationEvidence,
    SourceRatingEvidence,
    SourceReviewEvidence,
)
from backend.services.credit_ledger import CreditLedger

logger = get_logger("novelnexus.backend.royalroad_evidence")

# API.SH documents "at least 120 seconds"; use a finite 120s timeout.
REQUEST_TIMEOUT_SECONDS = 120
CACHE_TTL_SECONDS = 24 * 60 * 60
MAX_REVIEW_TEXT_LENGTH = 10000
MAX_REVIEWS = 100
RATING_SCALE = 5.0

# Keyed by Royal Road fiction ID. Values are (monotonic_timestamp, evidence).
# Empty evidence is cached too, to avoid repeat paid requests for missing data.
_cache: dict[str, tuple[float, CandidateEvaluationEvidence]] = {}
_cache_lock = threading.Lock()

_ledger: CreditLedger | None = None
_ledger_lock = threading.Lock()

# Common placeholder values that must never be treated as a real key. Matched
# case-insensitively as whole values (or a "replace-with" prefix) so a genuine
# key that merely contains a similar substring is not rejected.
_PLACEHOLDER_KEYS = {
    "your-own-api-sh-key",
    "changeme",
    "replace-with",
}
MAX_ERROR_MESSAGE_LENGTH = 200


class EvidenceRequestError(Exception):
    """A non-2xx provider response with a captured status and safe detail."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"HTTP {status_code}: {message or 'no detail'}")


def is_placeholder_key(key: str) -> bool:
    """Return True for empty or obvious placeholder keys (case-insensitive)."""
    normalized = (key or "").strip().casefold()
    if not normalized:
        return True
    if normalized in _PLACEHOLDER_KEYS:
        return True
    return normalized.startswith("replace-with")


def is_configured() -> bool:
    """Enabled only with the flag on and a real (non-placeholder) key set."""
    return bool(
        settings.royalroad_evidence_enabled
        and settings.royalroad_api_key
        and not is_placeholder_key(settings.royalroad_api_key)
    )


def _sanitize_message(text: str) -> str:
    """Collapse whitespace, drop non-printable chars, and cap at 200 chars."""
    collapsed = " ".join(text.split())
    printable = "".join(ch for ch in collapsed if ch.isprintable())
    return printable[:MAX_ERROR_MESSAGE_LENGTH]


def _safe_provider_message(response: object) -> str:
    """Extract a short, sanitized provider error string; never the full body."""
    try:
        data = response.json()
    except ValueError:
        return ""
    if isinstance(data, dict):
        error = data.get("error")
        if isinstance(error, str):
            return _sanitize_message(error)
    return ""


def _get_ledger() -> CreditLedger:
    """Return the process-local credit ledger built from current settings."""
    global _ledger
    if _ledger is None:
        with _ledger_lock:
            if _ledger is None:
                _ledger = CreditLedger(
                    settings.royalroad_credit_ledger_path,
                    settings.royalroad_monthly_credit_limit,
                )
    return _ledger


def _is_enabled() -> bool:
    """Enabled only when the flag is on and a real (non-placeholder) key exists."""
    return is_configured()


def extract_fiction_id(book: object) -> str | None:
    """Return the numeric Royal Road fiction ID for a Royal Road book, else None."""
    if getattr(book, "source", None) != "royalroad":
        return None
    external_id = getattr(book, "external_id", None)
    if external_id is None:
        return None
    text = str(external_id).strip()
    if text.isdigit():
        return text
    match = re.search(r"/fiction/(\d+)", text)
    return match.group(1) if match else None


def _cache_get(fiction_id: str) -> CandidateEvaluationEvidence | None:
    now = time.monotonic()
    with _cache_lock:
        entry = _cache.get(fiction_id)
        if entry is None:
            return None
        timestamp, evidence = entry
        if now - timestamp < CACHE_TTL_SECONDS:
            return evidence
        # Expired: drop so a future call may refresh (never automatic).
        _cache.pop(fiction_id, None)
    return None


def _cache_set(fiction_id: str, evidence: CandidateEvaluationEvidence) -> None:
    with _cache_lock:
        _cache[fiction_id] = (time.monotonic(), evidence)


def _get_json(url: str, params: dict) -> object:
    """Single GET request with the API key header and a finite timeout.

    No retries are performed. The API key is sent only in the header and is
    never logged. A non-2xx response raises EvidenceRequestError carrying the
    status code and a short sanitized provider message (never the full body).
    """
    response = requests.get(
        url,
        params=params,
        headers={"x-api-key": settings.royalroad_api_key},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    if response.status_code >= 400:
        raise EvidenceRequestError(
            response.status_code, _safe_provider_message(response)
        )
    return response.json()


def _reference_url(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _map_ratings(fiction: object) -> list[SourceRatingEvidence]:
    """Map only the genuine overall score and rating count.

    The four sub-scores (style/story/grammar/character) are intentionally not
    mapped into fabricated separate overall ratings.
    """
    if not isinstance(fiction, dict) or fiction.get("success") is False:
        return []
    scores = fiction.get("scores")
    stats = fiction.get("stats")
    if not isinstance(scores, dict) or not isinstance(stats, dict):
        return []
    overall = scores.get("overall")
    rating_count = stats.get("ratings")
    if isinstance(overall, bool) or not isinstance(overall, (int, float)):
        return []
    if isinstance(rating_count, bool) or not isinstance(rating_count, int):
        return []
    if rating_count < 0:
        return []
    try:
        rating = SourceRatingEvidence(
            source="royalroad",
            average_rating=float(overall),
            rating_count=rating_count,
            rating_scale=RATING_SCALE,
            reference_url=_reference_url(fiction.get("url")),
        )
    except ValidationError:
        return []
    return [rating]


def _map_reviews(payload: object) -> list[SourceReviewEvidence]:
    if not isinstance(payload, dict) or payload.get("success") is False:
        return []
    raw_reviews = payload.get("reviews")
    if not isinstance(raw_reviews, list):
        return []
    mapped: list[SourceReviewEvidence] = []
    for item in raw_reviews[:MAX_REVIEWS]:
        if not isinstance(item, dict):
            continue
        review_id = item.get("id")
        text = item.get("text")
        if review_id is None or not isinstance(text, str) or not text.strip():
            continue
        try:
            mapped.append(
                SourceReviewEvidence(
                    review_id=str(review_id),
                    source="royalroad",
                    text=text[:MAX_REVIEW_TEXT_LENGTH],
                    reference_url=_reference_url(item.get("url")),
                )
            )
        except ValidationError:
            continue
    return mapped


def _collect(fiction_id: str) -> CandidateEvaluationEvidence:
    """Make at most one fiction request and one reviews request (page 1).

    One credit is reserved (and persisted) before each request. If the monthly
    limit is reached, that request is skipped. Reservations are not refunded on
    failure or timeout, since the provider may still have processed the request.
    """
    base = settings.royalroad_evidence_base_url.rstrip("/")
    ledger = _get_ledger()
    ratings: list[SourceRatingEvidence] = []
    reviews: list[SourceReviewEvidence] = []

    if ledger.reserve():
        try:
            fiction = _get_json(
                f"{base}/royalroad/v1/fiction", {"id": fiction_id, "raw": 0}
            )
            ratings = _map_ratings(fiction)
        except EvidenceRequestError as exc:
            logger.warning(
                "Royal Road fiction evidence unavailable status=%s detail=%s",
                exc.status_code,
                exc.message or "none",
            )
        except (requests.RequestException, ValueError) as exc:
            logger.warning(
                "Royal Road fiction evidence unavailable error_type=%s",
                type(exc).__name__,
            )
    else:
        logger.warning(
            "Royal Road monthly credit limit reached; skipping fiction evidence"
        )

    if ledger.reserve():
        try:
            reviews_payload = _get_json(
                f"{base}/royalroad/v1/reviews",
                {"id": fiction_id, "sort": "top", "page": 1, "raw": 0},
            )
            reviews = _map_reviews(reviews_payload)
        except EvidenceRequestError as exc:
            logger.warning(
                "Royal Road review evidence unavailable status=%s detail=%s",
                exc.status_code,
                exc.message or "none",
            )
        except (requests.RequestException, ValueError) as exc:
            logger.warning(
                "Royal Road review evidence unavailable error_type=%s",
                type(exc).__name__,
            )
    else:
        logger.warning(
            "Royal Road monthly credit limit reached; skipping review evidence"
        )

    return CandidateEvaluationEvidence(ratings=ratings, reviews=reviews)


def fetch_candidate_evidence(book: object) -> CandidateEvaluationEvidence:
    """Return Royal Road evidence for a book, or empty evidence.

    Returns empty evidence without any network request when the feature is
    disabled, the key is missing, the book is not a Royal Road book, or no
    numeric fiction ID can be extracted. Never raises for source failures.
    """
    empty = CandidateEvaluationEvidence()
    if not _is_enabled():
        return empty

    fiction_id = extract_fiction_id(book)
    if fiction_id is None:
        return empty

    cached = _cache_get(fiction_id)
    if cached is not None:
        return cached

    try:
        evidence = _collect(fiction_id)
    except Exception as exc:  # never crash the recommendation request
        logger.warning(
            "Royal Road evidence collection failed error_type=%s",
            type(exc).__name__,
        )
        evidence = CandidateEvaluationEvidence()

    _cache_set(fiction_id, evidence)
    return evidence


def clear_cache() -> None:
    """Clear the in-memory evidence cache and reset the ledger (used by tests)."""
    global _ledger
    with _cache_lock:
        _cache.clear()
    with _ledger_lock:
        _ledger = None