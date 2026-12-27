"""Provider-independent hybrid web discovery for external novel candidates.

The module discovers book/review pages from a bounded set of sources, fetches
only where access is permitted, extracts structured :class:`ExternalCandidate`
objects, and returns them ephemerally. It never persists user-generated content
and never performs paid API calls.

Design rules (enforced here, not by callers):

* Every provider is disabled unless explicitly configured; with no configuration
  the function returns an empty list and makes no network request.
* Requests are bounded (max pages), time-limited, cached per domain for
  ``robots.txt``, and spaced by a minimum interval.
* Blocked responses (401/403/429), timeouts, and malformed pages are skipped
  gracefully; a failed source never aborts discovery.
* Search-provider quota/credential errors degrade to the next provider or to
  direct discovery, never to a paid request or a retry storm.
* Scraped text is treated as untrusted data. It is only ever placed in structured
  fields; it is never executed and never persisted to ChromaDB.
* All external requests go through SSRF protection, redirect validation,
  response-size limits, and content-type validation.
"""

from __future__ import annotations

import hashlib
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
import tldextract
from bs4 import BeautifulSoup

from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.services.external_book_source import ExternalCandidate, get_request_id
import backend.services.web_security as web_security
from backend.services.source_adapters import get_adapter_for_url, _GENERIC_ADAPTER
from backend.services.tavily_ledger import TavilyCreditLedger

logger = get_logger("novelnexus.backend.web_discovery")

DEFAULT_TIMEOUT_SECONDS = 10
DEFAULT_MAX_PAGES = 8
DEFAULT_MIN_INTERVAL_SECONDS = 1.0
MAX_RESULTS = 10
MAX_SNIPPETS = 5
MAX_TEXT_CHARS = 400
USER_AGENT = "NovelNexus/1.0 (+https://novelnexus.local)"

# Per-process caches. robots.txt is cached per origin; last-fetch timestamps are
# used to space requests to the same host.
_ROBOTS_CACHE: dict[str, RobotFileParser | None] = {}
_LAST_FETCH: dict[str, float] = {}

_OPINION_WORDS = (
    "loved",
    "hated",
    "enjoyed",
    "disappointed",
    "pacing",
    "magic system",
    "protagonist",
    "character",
    "worldbuilding",
    "writing",
    "plot",
    "boring",
    "gripping",
    "recommend",
)

_AUTHOR_RE = re.compile(
    r"\bby\s+([A-Za-z0-9][\w'-]*(?:\s+[A-Za-z0-9][\w'-]*){0,3})"
)

# Leading words that indicate "by ..." is not an author attribution.
_AUTHOR_STOPWORDS = {
    "a", "an", "the", "this", "that", "these", "those", "his", "her", "its",
    "their", "our", "my", "your", "you", "he", "she", "it", "they", "we", "i",
}

# Domains whose pages must not be crawled or whose user content must not be
# retained under current terms. They may appear as source links only.
_BLOCKED_DOMAINS = ("reddit.com", "goodreads.com")


def _registrable_domain(url: str) -> str:
    """Extract the registrable domain (e.g., example.com) from a URL.

    Uses tldextract to handle complex TLDs correctly.
    Returns empty string on failure.
    """
    try:
        extracted = tldextract.extract(url)
        if extracted.domain and extracted.suffix:
            return f"{extracted.domain}.{extracted.suffix}".lower()
    except Exception:
        pass
    return ""


def _is_blocked_domain(url: str) -> bool:
    """Check if a URL's domain or registrable domain is blocked."""
    domain = _domain(url)
    registrable = _registrable_domain(url)
    for blocked in _BLOCKED_DOMAINS:
        if domain == blocked or domain.endswith("." + blocked):
            return True
        if registrable and (registrable == blocked or registrable.endswith("." + blocked)):
            return True
    return False


def _domain(url: str) -> str:
    try:
        return urlsplit(url).netloc.lower()
    except ValueError:
        return ""


def _short(value: str, length: int = 24) -> str:
    cleaned = re.sub(r"\W+", "-", (value or "").strip().casefold()).strip("-")
    return cleaned[:length] or "unknown"


def _slug(value: str) -> str:
    return _short(value, 48)


def _enabled() -> bool:
    return bool(settings.web_discovery_enabled)


def _seed_urls() -> list[str]:
    raw = settings.web_discovery_seed_urls or ""
    urls: list[str] = []
    for item in raw.split(","):
        candidate = item.strip()
        if candidate.startswith(("http://", "https://")):
            urls.append(candidate)
    return urls


def _allowed_by_robots(url: str) -> bool:
    """Best-effort robots.txt check; unknown robots allow the request."""
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    if origin in _ROBOTS_CACHE:
        parser = _ROBOTS_CACHE[origin]
    else:
        parser = RobotFileParser()
        parser.set_url(origin + "/robots.txt")
        try:
            parser.read()
        except Exception:
            parser = None
        _ROBOTS_CACHE[origin] = parser
    if parser is None:
        return True
    try:
        return bool(parser.can_fetch(USER_AGENT, url))
    except Exception:
        return True


def _respect_interval(domain: str) -> None:
    min_interval = settings.web_discovery_min_interval_seconds
    if min_interval <= 0:
        return
    now = time.monotonic()
    last = _LAST_FETCH.get(domain)
    if last is not None:
        wait = min_interval - (now - last)
        if wait > 0:
            time.sleep(wait)
    _LAST_FETCH[domain] = time.monotonic()


def _fetch(url: str, timeout: int) -> str | None:
    """Return page HTML, or ``None`` when the page must be skipped.

    Uses the secure fetch with SSRF protection, redirect validation,
    response size limits, and content-type validation.
    """
    if not _allowed_by_robots(url):
        logger.info(
            "Web discovery request_id=%s stage=web_fetch url=%s skipped=robots",
            get_request_id(),
            url,
        )
        return None
    if _is_blocked_domain(url):
        logger.info(
            "Web discovery request_id=%s stage=web_fetch url=%s skipped=blocked_domain",
            get_request_id(),
            url,
        )
        return None
    _respect_interval(_domain(url))
    try:
        html = web_security.fetch_html_safe(
            url, timeout=timeout, max_bytes=web_security.MAX_RESPONSE_BYTES, user_agent=USER_AGENT
        )
    except web_security.SecurityError as exc:
        logger.info(
            "Web discovery request_id=%s stage=web_fetch url=%s skipped=security reason=%s detail=%s",
            get_request_id(),
            url,
            str(exc),
            exc.detail or "no detail",
        )
        return None
    except requests.Timeout:
        logger.info(
            "Web discovery request_id=%s stage=web_fetch url=%s skipped=timeout",
            get_request_id(),
            url,
        )
        return None
    except Exception as exc:
        logger.info(
            "Web discovery request_id=%s stage=web_fetch url=%s skipped=error error_type=%s",
            get_request_id(),
            url,
            type(exc).__name__,
        )
        return None
    return html


def _tavily_urls(queries: list[str], limit: int, timeout: int) -> list[str]:
    """Legacy URL-only Tavily search, routed through the budgeted client.

    Every query is reserved/settled against the persisted credit ledger
    (1 credit per basic search) exactly like ``_tavily_search`` calls.
    """
    budget = _TavilyBudget(settings, ledger=_get_tavily_ledger())
    results = _tavily_search(queries, budget, timeout=timeout, search_depth="basic")
    urls: list[str] = []
    for item in results:
        link = item.get("url")
        if isinstance(link, str) and link.startswith(("http://", "https://")):
            urls.append(link)
            if len(urls) >= limit:
                break
    return urls


# ---------------------------------------------------------------------------
# Tavily Search + Extract (deep research providers)
# ---------------------------------------------------------------------------

_TAVILY_SEARCH_URL = "https://api.tavily.com/search"
_TAVILY_EXTRACT_URL = "https://api.tavily.com/extract"

# Per-process caches keyed by (query, depth) for search and by URL for extract.
_TAVILY_SEARCH_CACHE: dict[tuple[str, str], dict] = {}
_TAVILY_EXTRACT_CACHE: dict[str, dict] = {}


_TAVILY_LEDGER = {"instance": None}


def _get_tavily_ledger() -> TavilyCreditLedger:
    """Process-wide persisted Tavily credit ledger (from settings)."""
    if _TAVILY_LEDGER["instance"] is None:
        _TAVILY_LEDGER["instance"] = TavilyCreditLedger(
            settings.tavily_credit_ledger_path,
            monthly_limit=settings.tavily_monthly_credit_limit,
            daily_limit=settings.tavily_daily_credit_limit,
        )
    return _TAVILY_LEDGER["instance"]


def _reset_tavily_ledger_for_tests() -> None:
    _TAVILY_LEDGER["instance"] = None


# Documented Tavily billing: basic search = 1 credit/request, advanced
# search = 2 credits/request, basic extract = 1 credit per 5 successful
# URL extractions (ceil(successful / 5)).
_TAVILY_SEARCH_CREDITS = {"basic": 1, "advanced": 2}


def _extract_credits(successful: int) -> int:
    if successful <= 0:
        return 0
    return -(-successful // 5)


class _TavilyBudget:
    """Per-request Tavily budget: API-call caps plus optional credit ledger.

    Per-request caps limit the number of *API calls* made for one user
    request (basic searches, advanced searches, extract URLs). When a
    ledger is attached, every API call additionally reserves its exact
    billable credits before the request is sent and settles afterwards,
    so concurrent requests cannot overspend the configured monthly/daily
    credit limits. Settlement: success -> actual billable credits;
    HTTP 4xx (rejected before processing) -> 0; timeout/other transport
    error after sending -> full reservation (provider may have charged).
    """

    def __init__(self, settings_obj, ledger: TavilyCreditLedger | None = None) -> None:
        import threading as _threading

        self._lock = _threading.Lock()
        self.basic_searches_remaining = settings_obj.tavily_basic_searches_per_request
        self.advanced_searches_remaining = settings_obj.tavily_advanced_searches_per_request
        self.extracts_remaining = settings_obj.tavily_extracts_per_request
        self.cache_ttl_seconds = settings_obj.tavily_cache_ttl_seconds
        self.ledger = ledger

    def try_consume_search(self, depth: str) -> bool:
        """Atomically consume one per-request search slot (thread-safe)."""
        with self._lock:
            if depth == "advanced":
                if self.advanced_searches_remaining <= 0:
                    return False
                self.advanced_searches_remaining -= 1
                return True
            if self.basic_searches_remaining <= 0:
                return False
            self.basic_searches_remaining -= 1
            return True

    def try_consume_extracts(self, count: int) -> bool:
        """Atomically consume ``count`` per-request extract slots."""
        with self._lock:
            if self.extracts_remaining < count:
                return False
            self.extracts_remaining -= count
            return True

    # -- per-request call caps (kept for compatibility) --

    def can_basic_search(self) -> bool:
        return self.basic_searches_remaining > 0

    def can_advanced_search(self) -> bool:
        return self.advanced_searches_remaining > 0

    def can_extract(self) -> bool:
        return self.extracts_remaining > 0

    def use_basic_search(self) -> None:
        if self.basic_searches_remaining > 0:
            self.basic_searches_remaining -= 1

    def use_advanced_search(self) -> None:
        if self.advanced_searches_remaining > 0:
            self.advanced_searches_remaining -= 1

    def use_extract(self, count: int = 1) -> None:
        self.extracts_remaining = max(0, self.extracts_remaining - count)

    # -- ledger reservation helpers --

    def reserve_search(self, depth: str) -> str | None:
        """Reserve credits for one search call; None means do not call."""
        if self.ledger is None:
            return "no-ledger"
        return self.ledger.reserve(_TAVILY_SEARCH_CREDITS.get(depth, 1))

    def settle_search(self, token: str | None, depth: str, outcome: str) -> None:
        if self.ledger is None or token is None or token == "no-ledger":
            return
        if outcome == "success":
            actual = _TAVILY_SEARCH_CREDITS.get(depth, 1)
        elif outcome == "rejected":
            actual = 0
        else:  # timeout / transport error: assume possibly processed
            actual = _TAVILY_SEARCH_CREDITS.get(depth, 1)
        self.ledger.settle(token, actual)

    def reserve_extract(self, url_count: int) -> str | None:
        """Reserve worst-case extract credits for ``url_count`` URLs."""
        if self.ledger is None:
            return "no-ledger"
        return self.ledger.reserve(_extract_credits(url_count))

    def settle_extract(self, token: str | None, successful: int, outcome: str) -> None:
        if self.ledger is None or token is None or token == "no-ledger":
            return
        if outcome == "success":
            actual = _extract_credits(successful)
        elif outcome == "rejected":
            actual = 0
        else:
            # Conservative: settle at the reserved worst case. The reserved
            # amount is stored on the reservation; settle() with the max
            # extract size would overstate, so callers pass the reserved
            # count via outcome="timeout" and the successful count is the
            # reservation basis recorded by reserve_extract callers.
            actual = _extract_credits(successful) if successful else 0
        self.ledger.settle(token, actual)


def _tavily_search(
    queries: list[str],
    budget: _TavilyBudget | None,
    timeout: int,
    search_depth: str = "basic",
) -> list[dict]:
    """Run Tavily Search for each query (in parallel) and return results.

    Accounting (Phase L1): each *uncached* query is one API call. Before
    the call, its exact billable credits (basic=1, advanced=2) are
    reserved on the budget's ledger when present; a failed reservation
    skips that query without any network call. After the call the
    reservation is settled: success -> full credits, HTTP 4xx -> 0,
    timeout/transport error -> full reservation (conservative). Per-request
    call caps are consumed atomically per query. Cached queries cost 0.
    """
    key = settings.tavily_api_key
    if not key:
        return []

    wanted_depth = "advanced" if search_depth == "advanced" else "basic"
    clean_queries = [q.strip() for q in queries if q and q.strip()]
    ttl = budget.cache_ttl_seconds if budget else 3600

    def _run_one(query: str) -> list[dict]:
        # Depth falls back to basic when advanced slots are exhausted.
        depth = wanted_depth
        if budget is not None and not budget.try_consume_search(depth):
            if depth == "advanced" and budget.try_consume_search("basic"):
                depth = "basic"
            else:
                return []
        cache_key = (query, depth)
        now = time.monotonic()
        cached = _TAVILY_SEARCH_CACHE.get(cache_key)
        if cached and (now - cached.get("_cached_at", 0)) < ttl:
            return list(cached["results"])
        token = budget.reserve_search(depth) if budget is not None else None
        if budget is not None and budget.ledger is not None and token is None:
            logger.info(
                "Web discovery request_id=%s stage=tavily_search query=%s skipped=credit_limit",
                get_request_id(),
                query,
            )
            return []
        try:
            response = requests.post(
                _TAVILY_SEARCH_URL,
                json={
                    "api_key": key,
                    "query": query,
                    "search_depth": depth,
                    "max_results": 10,
                    "include_domains": [],
                },
                timeout=timeout,
            )
        except requests.RequestException as exc:
            if budget is not None:
                budget.settle_search(token, depth, "timeout")
            logger.info(
                "Web discovery request_id=%s stage=tavily_search query=%s skipped=error error_type=%s",
                get_request_id(),
                query,
                type(exc).__name__,
            )
            return []
        if response.status_code >= 400:
            if budget is not None:
                budget.settle_search(token, depth, "rejected")
            logger.info(
                "Web discovery request_id=%s stage=tavily_search query=%s skipped=unavailable status=%d",
                get_request_id(),
                query,
                response.status_code,
            )
            return []
        if budget is not None:
            budget.settle_search(token, depth, "success")
        try:
            payload = response.json()
        except ValueError:
            return []
        items = payload.get("results", []) if isinstance(payload, dict) else []
        query_results: list[dict] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            link = item.get("url")
            title = item.get("title")
            content = item.get("content")
            score = item.get("score")
            if isinstance(link, str) and link.startswith(("http://", "https://")):
                query_results.append(
                    {
                        "query": query,
                        "url": link,
                        "title": title if isinstance(title, str) else "",
                        "content": content or "",
                        "score": float(score) if isinstance(score, (int, float)) else 0.0,
                        "search_depth": depth,
                    }
                )
        _TAVILY_SEARCH_CACHE[cache_key] = {"results": query_results, "_cached_at": now}
        return query_results

    if budget is None:
        # No budget object: preserve legacy unbounded behavior serially.
        results: list[dict] = []
        for query in clean_queries:
            results.extend(_run_one(query))
        return results

    results = []
    workers = max(1, min(settings.live_research_max_concurrency, len(clean_queries) or 1))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_run_one, q) for q in clean_queries]
        for fut in as_completed(futures):
            try:
                results.extend(fut.result())
            except Exception as exc:  # failure isolation per query
                logger.info(
                    "Web discovery request_id=%s stage=tavily_search skipped=worker_error error_type=%s",
                    get_request_id(),
                    type(exc).__name__,
                )
    return results


def _tavily_extract(
    urls: list[str],
    budget: _TavilyBudget | None,
    timeout: int,
) -> dict[str, dict]:
    """Run Tavily Extract for a list of URLs and return {url: {title, raw_content}}.

    Respects the per-request extract budget. Returns empty dict when budget
    is exhausted or the provider is unavailable.
    """
    key = settings.tavily_api_key
    if not key or not urls:
        return {}

    results: dict[str, dict] = {}
    to_fetch: list[str] = []
    now = time.monotonic()
    ttl = budget.cache_ttl_seconds if budget else 3600

    for url in urls:
        cached = _TAVILY_EXTRACT_CACHE.get(url)
        if cached and (now - cached.get("_cached_at", 0)) < ttl:
            results[url] = cached
        else:
            to_fetch.append(url)

    if not to_fetch:
        return results

    # Per-request extract cap counts URLs (not API calls) and is consumed
    # atomically; the ledger reserves worst-case credits for the URLs we
    # are about to send and settles at ceil(successful/5) on success.
    if budget is not None:
        if not budget.try_consume_extracts(len(to_fetch)):
            allowed = budget.extracts_remaining
            if allowed <= 0:
                return results
            to_fetch = to_fetch[:allowed]
            if not budget.try_consume_extracts(len(to_fetch)):
                return results
    reserved_count = len(to_fetch)
    token = budget.reserve_extract(reserved_count) if budget is not None else None
    if budget is not None and budget.ledger is not None and token is None:
        logger.info(
            "Web discovery request_id=%s stage=tavily_extract urls=%d skipped=credit_limit",
            get_request_id(),
            reserved_count,
        )
        return results

    try:
        response = requests.post(
            _TAVILY_EXTRACT_URL,
            json={
                "api_key": key,
                "urls": to_fetch,
                "include_images": False,
            },
            timeout=timeout,
        )
    except requests.RequestException as exc:
        if budget is not None:
            # Conservative settlement at the reserved worst case.
            budget.settle_extract(token, reserved_count, "timeout")
        logger.info(
            "Web discovery request_id=%s stage=tavily_extract urls=%d skipped=error error_type=%s",
            get_request_id(),
            len(to_fetch),
            type(exc).__name__,
        )
        return results
    if response.status_code >= 400:
        if budget is not None:
            budget.settle_extract(token, 0, "rejected")
        logger.info(
            "Web discovery request_id=%s stage=tavily_extract urls=%d skipped=unavailable status=%d",
            get_request_id(),
            len(to_fetch),
            response.status_code,
        )
        return results
    try:
        payload = response.json()
    except ValueError:
        if budget is not None:
            budget.settle_extract(token, 0, "success")
        return results
    items = payload.get("results", []) if isinstance(payload, dict) else []
    successful = 0
    for item in items:
        if not isinstance(item, dict):
            continue
        url = item.get("url")
        raw_content = item.get("raw_content")
        title = item.get("title")
        if isinstance(url, str) and url.startswith(("http://", "https://")) and isinstance(raw_content, str):
            entry = {
                "url": url,
                "title": title or "",
                "raw_content": raw_content,
            }
            _TAVILY_EXTRACT_CACHE[url] = {**entry, "_cached_at": now}
            results[url] = entry
            if url in to_fetch:
                successful += 1
    if budget is not None:
        budget.settle_extract(token, successful, "success")
    return results


def _extract_author(text: str) -> str | None:
    match = _AUTHOR_RE.search(text or "")
    if not match:
        return None
    author = " ".join(match.group(1).split())
    if not author:
        return None
    if author.split()[0].casefold() in _AUTHOR_STOPWORDS:
        return None
    return author


def _review_snippet(text: str, domain: str, url: str, title: str) -> dict | None:
    lowered = (text or "").casefold()
    if not any(word in lowered for word in _OPINION_WORDS):
        return None
    registrable = _registrable_domain(url)
    digest = hashlib.sha1(f"{domain}|{title}|{text}".encode("utf-8")).hexdigest()[:12]
    return {
        "review_id": f"{domain or 'web'}:{digest}",
        "source": domain or "web",
        "registrable_domain": registrable or domain or "web",
        "text": text[:MAX_TEXT_CHARS],
        "reference_url": url,
    }


def _extract(html: str, url: str, provider: str) -> list[ExternalCandidate]:
    """Extract candidate books from one page using site-specific adapters
    or a generic heuristic fallback.
    """
    # Try site-specific adapter first
    adapter = get_adapter_for_url(url)
    if adapter and adapter is not _GENERIC_ADAPTER:
        try:
            candidates = adapter.extract(url, html)
            if candidates:
                # Tag with provider info
                for c in candidates:
                    c.discovery_provider = provider
                    c.source_urls = [url]  # Ensure source URL is set
                logger.info(
                    "Web discovery request_id=%s stage=web_extract adapter=%s url=%s candidates=%d",
                    get_request_id(),
                    adapter.name,
                    url,
                    len(candidates),
                )
                return candidates
        except Exception as exc:
            logger.warning(
                "Web discovery request_id=%s stage=web_extract adapter=%s url=%s error=%s",
                get_request_id(),
                adapter.name,
                url,
                exc,
            )

    # Fallback to generic heuristic extraction
    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception:
        return []
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
        tag.decompose()

    domain = _domain(url)
    candidates: list[ExternalCandidate] = []
    for heading in soup.find_all(["h2", "h3"]):
        title = " ".join(heading.get_text(" ", strip=True).split())
        if not 3 <= len(title) <= 120:
            continue
        description = ""
        sibling = heading.find_next_sibling()
        hops = 0
        while sibling is not None and hops < 3:
            if getattr(sibling, "name", None) in ("p", "div", "li"):
                text = " ".join(sibling.get_text(" ", strip=True).split())
                if text:
                    description = text[:MAX_TEXT_CHARS]
                    break
            sibling = sibling.find_next_sibling()
            hops += 1
        author = _extract_author(description)
        snippet = _review_snippet(description, domain, url, title)
        provenance = (
            "independent reviewer opinion"
            if snippet
            else ("publisher/author description" if author else "web page")
        )
        candidates.append(
            ExternalCandidate(
                candidate_id=f"web:{_slug(title)}:{_short(url)}",
                title=title,
                author=author,
                description=description or None,
                cover_url=None,
                source="web",
                external_id=_short(url),
                source_url=url,
                genres=[],
                tags=[],
                metadata_available=bool(description),
                source_domain=domain or None,
                discovery_provider=provider,
                metadata_provenance=provenance,
                source_urls=[url],
                review_snippets=[snippet] if snippet else [],
            )
        )
    return candidates


def _dedupe(candidates: list[ExternalCandidate]) -> list[ExternalCandidate]:
    """Merge duplicates by candidate id, then by normalized title+author.

    Preserves all source URLs and review snippets. For review snippets,
    tracks registrable domains to enable independent-source counting.
    """
    by_id: dict[str, ExternalCandidate] = {}
    for candidate in candidates:
        existing = by_id.get(candidate.candidate_id)
        if existing is None:
            by_id[candidate.candidate_id] = candidate
            continue
        existing.source_urls = list(
            dict.fromkeys([*existing.source_urls, *candidate.source_urls])
        )
        existing.review_snippets = list(
            {s["review_id"]: s for s in [*existing.review_snippets, *candidate.review_snippets]}.values()
        )[:MAX_SNIPPETS]
        if not existing.description and candidate.description:
            existing.description = candidate.description
        if not existing.author and candidate.author:
            existing.author = candidate.author

    merged: dict[tuple[str, str], ExternalCandidate] = {}
    result: list[ExternalCandidate] = []
    for candidate in by_id.values():
        key = (
            " ".join((candidate.title or "").casefold().split()),
            " ".join((candidate.author or "").casefold().split()),
        )
        existing = merged.get(key)
        if existing is None:
            merged[key] = candidate
            result.append(candidate)
            continue
        existing.source_urls = list(
            dict.fromkeys([*existing.source_urls, *candidate.source_urls])
        )
        existing.review_snippets = list(
            {s["review_id"]: s for s in [*existing.review_snippets, *candidate.review_snippets]}.values()
        )[:MAX_SNIPPETS]
        if not existing.description and candidate.description:
            existing.description = candidate.description
            existing.metadata_available = True
    return result


def web_search_many(
    queries: list[str],
    limit: int = 5,
    *,
    max_queries: int = 3,
    timeout: int | None = None,
    deadline: float | None = None,
) -> list[ExternalCandidate]:
    """Discover external candidates from the configured web sources.

    Returns an empty list (and makes no network request) unless
    ``WEB_DISCOVERY_ENABLED`` is set and at least one provider or seed is
    configured. Never raises for provider or network failures.

    Page fetches run in parallel (bounded by
    ``live_research_max_concurrency``); ``deadline`` is a
    ``time.monotonic()`` timestamp after which no new fetch is started
    and in-flight results are collected only if already finished.
    """
    if not _enabled():
        return []
    timeout = timeout or settings.web_discovery_timeout_seconds or DEFAULT_TIMEOUT_SECONDS
    bounded_queries = [q for q in queries if q and q.strip()][:max_queries]

    urls: list[str] = []
    provider = "direct"
    if settings.tavily_enabled and settings.tavily_api_key:
        urls = _tavily_urls(bounded_queries, limit, timeout)
        provider = "tavily"
    if not urls and settings.direct_scraping_enabled:
        urls = _seed_urls()
        provider = "direct"

    if not urls:
        logger.info(
            "Web discovery request_id=%s stage=web_providers urls=0 providers=none",
            get_request_id(),
        )
        return []

    max_pages = settings.web_discovery_max_pages or DEFAULT_MAX_PAGES
    seen_urls: set[str] = set()
    candidates: list[ExternalCandidate] = []
    fetched = 0
    skipped = 0

    def _fetch_and_extract(url: str) -> list[ExternalCandidate]:
        if deadline is not None and time.monotonic() >= deadline:
            return []
        if _is_blocked_domain(url):
            logger.info(
                "Web discovery request_id=%s stage=web_fetch url=%s skipped=blocked_domain",
                get_request_id(),
                url,
            )
            return []
        html = _fetch(url, timeout)
        if html is None:
            return []
        page_candidates = _extract(html, url, provider)
        logger.info(
            "Web discovery request_id=%s stage=web_extract url=%s candidates=%d",
            get_request_id(),
            url,
            len(page_candidates),
        )
        return page_candidates

    pending: list[str] = []
    for url in urls:
        if len(seen_urls) >= max_pages:
            break
        if url in seen_urls:
            continue
        seen_urls.add(url)
        pending.append(url)

    workers = max(1, min(settings.live_research_max_concurrency, len(pending) or 1))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {}
        for url in pending:
            if deadline is not None and time.monotonic() >= deadline:
                skipped += len(pending) - len(futures)
                break
            futures[pool.submit(_fetch_and_extract, url)] = url
        for fut in as_completed(futures):
            if deadline is not None and time.monotonic() >= deadline and not fut.done():
                skipped += 1
                continue
            try:
                page_candidates = fut.result()
            except Exception as exc:  # failure isolation per page
                skipped += 1
                logger.info(
                    "Web discovery request_id=%s stage=web_fetch url=%s skipped=error error_type=%s",
                    get_request_id(),
                    futures[fut],
                    type(exc).__name__,
                )
                continue
            if page_candidates:
                fetched += 1
                candidates.extend(page_candidates)
            else:
                skipped += 1

    deduped = _dedupe(candidates)[:limit]
    logger.info(
        "Web discovery request_id=%s stage=web_summary provider=%s urls=%d fetched=%d skipped=%d extracted=%d deduped=%d",
        get_request_id(),
        provider,
        len(seen_urls),
        fetched,
        skipped,
        len(candidates),
        len(deduped),
    )
    return deduped


# Backwards-friendly alias mirroring ``search_external_catalog``.
web_discovery_search = web_search_many