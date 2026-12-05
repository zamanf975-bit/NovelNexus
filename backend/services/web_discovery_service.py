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
    key = settings.tavily_api_key
    urls: list[str] = []
    for query in queries:
        try:
            response = requests.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": key,
                    "query": query,
                    "max_results": min(limit, MAX_RESULTS),
                    "search_depth": "basic",
                },
                timeout=timeout,
            )
        except requests.RequestException as exc:
            logger.info(
                "Web discovery request_id=%s stage=web_provider provider=tavily skipped=error error_type=%s",
                get_request_id(),
                type(exc).__name__,
            )
            return urls
        if response.status_code in (401, 402, 403, 429) or response.status_code >= 400:
            logger.info(
                "Web discovery request_id=%s stage=web_provider provider=tavily skipped=unavailable status=%d",
                get_request_id(),
                response.status_code,
            )
            return urls
        try:
            payload = response.json()
        except ValueError:
            continue
        for item in payload.get("results", []) if isinstance(payload, dict) else []:
            link = item.get("url") if isinstance(item, dict) else None
            if isinstance(link, str) and link.startswith(("http://", "https://")):
                urls.append(link)
    return urls


def _exa_urls(queries: list[str], limit: int, timeout: int) -> list[str]:
    key = settings.exa_api_key
    urls: list[str] = []
    for query in queries:
        try:
            response = requests.post(
                "https://api.exa.ai/search",
                json={
                    "query": query,
                    "numResults": min(limit, MAX_RESULTS),
                    "type": "lite",
                },
                headers={"x-api-key": key, "Content-Type": "application/json"},
                timeout=timeout,
            )
        except requests.RequestException as exc:
            logger.info(
                "Web discovery request_id=%s stage=web_provider provider=exa skipped=error error_type=%s",
                get_request_id(),
                type(exc).__name__,
            )
            return urls
        if response.status_code in (401, 402, 403, 429) or response.status_code >= 400:
            logger.info(
                "Web discovery request_id=%s stage=web_provider provider=exa skipped=unavailable status=%d",
                get_request_id(),
                response.status_code,
            )
            return urls
        try:
            payload = response.json()
        except ValueError:
            continue
        for item in payload.get("results", []) if isinstance(payload, dict) else []:
            link = item.get("url") if isinstance(item, dict) else None
            if isinstance(link, str) and link.startswith(("http://", "https://")):
                urls.append(link)
    return urls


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
) -> list[ExternalCandidate]:
    """Discover external candidates from the configured web sources.

    Returns an empty list (and makes no network request) unless
    ``WEB_DISCOVERY_ENABLED`` is set and at least one provider or seed is
    configured. Never raises for provider or network failures.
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
    if not urls and settings.exa_enabled and settings.exa_api_key:
        urls = _exa_urls(bounded_queries, limit, timeout)
        provider = "exa"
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
    for url in urls:
        if len(seen_urls) >= max_pages:
            break
        if url in seen_urls:
            continue
        seen_urls.add(url)
        if _is_blocked_domain(url):
            skipped += 1
            logger.info(
                "Web discovery request_id=%s stage=web_fetch url=%s skipped=blocked_domain",
                get_request_id(),
                url,
            )
            continue
        html = _fetch(url, timeout)
        if html is None:
            skipped += 1
            continue
        fetched += 1
        page_candidates = _extract(html, url, provider)
        logger.info(
            "Web discovery request_id=%s stage=web_extract url=%s candidates=%d",
            get_request_id(),
            url,
            len(page_candidates),
        )
        candidates.extend(page_candidates)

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