"""Site-specific source adapters for known book/review websites.

These adapters implement extraction logic for specific websites where
the HTML structure is known and stable. They are registered in the
adapter registry and automatically selected based on URL matching.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

from bs4 import BeautifulSoup

from backend.core.logging_config import get_logger
from backend.services.external_book_source import ExternalCandidate
from backend.services.source_adapters import BaseSourceAdapter, register_adapter
from backend.services.web_discovery_service import _review_snippet, _short, _slug

logger = get_logger("novelnexus.backend.site_adapters")


# ======================================================================
# Progression Fantasy / Fantasy Review Sites
# ======================================================================

class RoyalRoadAdapter(BaseSourceAdapter):
    """Adapter for Royal Road fiction pages.

    Note: Royal Road has API access restrictions. This adapter only works
    for publicly accessible pages and respects robots.txt.
    """

    name = "royalroad"
    supported_domains = ("royalroad.com",)
    supported_path_prefixes = ("/fiction/",)

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        candidates: list[ExternalCandidate] = []
        try:
            soup = BeautifulSoup(html, "html.parser")
            # Royal Road fiction pages have specific structure
            title_elem = soup.select_one(".fic-title h1, h1.fic-title, h1")
            if not title_elem:
                return candidates

            title = title_elem.get_text(strip=True)
            if not title or len(title) > 200:
                return candidates

            # Author
            author_elem = soup.select_one(".fic-author a, .author a")
            author = author_elem.get_text(strip=True) if author_elem else None

            # Description
            desc_elem = soup.select_one(".description, #description, .fic-synopsis, div.description")
            description = desc_elem.get_text(strip=True)[:500] if desc_elem else None

            # Tags/genres
            tags = []
            for tag_elem in soup.select(".tags a, .genre a, .tag"):
                tag_text = tag_elem.get_text(strip=True)
                if tag_text and tag_text not in tags:
                    tags.append(tag_text)

            # Review snippets from the page (if any visible)
            review_snippets = []
            for review_elem in soup.select(".review-content, .review-text, .chapter-comment"):
                text = review_elem.get_text(strip=True)
                if text and len(text) > 20:
                    snippet = _review_snippet(text, "royalroad.com", url, title)
                    if snippet:
                        review_snippets.append(snippet)

            external_id = ""
            match = re.search(r"/fiction/(\d+)", url)
            if match:
                external_id = match.group(1)

            candidates.append(
                ExternalCandidate(
                    candidate_id=f"royalroad:{external_id or _slug(title)}:{_short(url)}",
                    title=title,
                    author=author,
                    description=description,
                    cover_url=None,
                    source="royalroad",
                    external_id=external_id or _short(url),
                    source_url=url,
                    genres=[],
                    tags=tags,
                    metadata_available=bool(description or tags),
                    source_domain="royalroad.com",
                    discovery_provider="direct",
                    metadata_provenance="publisher/author description",
                    source_urls=[url],
                    review_snippets=review_snippets,
                )
            )
        except Exception as exc:
            logger.warning("RoyalRoadAdapter extraction failed for %s: %s", url, exc)
        return candidates


class ScribbleHubAdapter(BaseSourceAdapter):
    """Adapter for Scribble Hub fiction pages."""

    name = "scribblehub"
    supported_domains = ("scribblehub.com",)
    supported_path_prefixes = ("/series/",)

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        candidates: list[ExternalCandidate] = []
        try:
            soup = BeautifulSoup(html, "html.parser")
            title_elem = soup.select_one("#fic_title, .fic_title, h1")
            if not title_elem:
                return candidates

            title = title_elem.get_text(strip=True)
            if not title or len(title) > 200:
                return candidates

            author_elem = soup.select_one(".auth_name_fic a, .author a")
            author = author_elem.get_text(strip=True) if author_elem else None

            desc_elem = soup.select_one("#synopsis, .synopsis, .description")
            description = desc_elem.get_text(strip=True)[:500] if desc_elem else None

            tags = []
            for tag_elem in soup.select(".tags a, .genres a, .fic_genre"):
                tag_text = tag_elem.get_text(strip=True)
                if tag_text and tag_text not in tags:
                    tags.append(tag_text)

            review_snippets = []
            for review_elem in soup.select(".review_text, .review_content"):
                text = review_elem.get_text(strip=True)
                if text and len(text) > 20:
                    snippet = _review_snippet(text, "scribblehub.com", url, title)
                    if snippet:
                        review_snippets.append(snippet)

            external_id = ""
            match = re.search(r"/series/(\d+)", url)
            if match:
                external_id = match.group(1)

            candidates.append(
                ExternalCandidate(
                    candidate_id=f"scribblehub:{external_id or _slug(title)}:{_short(url)}",
                    title=title,
                    author=author,
                    description=description,
                    cover_url=None,
                    source="scribblehub",
                    external_id=external_id or _short(url),
                    source_url=url,
                    genres=[],
                    tags=tags,
                    metadata_available=bool(description or tags),
                    source_domain="scribblehub.com",
                    discovery_provider="direct",
                    metadata_provenance="publisher/author description",
                    source_urls=[url],
                    review_snippets=review_snippets,
                )
            )
        except Exception as exc:
            logger.warning("ScribbleHubAdapter extraction failed for %s: %s", url, exc)
        return candidates


class WattpadAdapter(BaseSourceAdapter):
    """Adapter for Wattpad story pages."""

    name = "wattpad"
    supported_domains = ("wattpad.com",)
    supported_path_prefixes = ("/story/",)

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        candidates: list[ExternalCandidate] = []
        try:
            soup = BeautifulSoup(html, "html.parser")
            title_elem = soup.select_one("h1[data-title], .story-title, h1")
            if not title_elem:
                return candidates

            title = title_elem.get_text(strip=True)
            if not title or len(title) > 200:
                return candidates

            author_elem = soup.select_one(".author-name, .username a, [data-author]")
            author = author_elem.get_text(strip=True) if author_elem else None

            desc_elem = soup.select_one(".description, .story-description, [data-description]")
            description = desc_elem.get_text(strip=True)[:500] if desc_elem else None

            tags = []
            for tag_elem in soup.select(".tags a, .tag-item, .genre"):
                tag_text = tag_elem.get_text(strip=True)
                if tag_text and tag_text not in tags:
                    tags.append(tag_text)

            # Wattpad often requires JS, so limited extraction without it
            external_id = ""
            match = re.search(r"/story/(\d+)", url)
            if match:
                external_id = match.group(1)

            candidates.append(
                ExternalCandidate(
                    candidate_id=f"wattpad:{external_id or _slug(title)}:{_short(url)}",
                    title=title,
                    author=author,
                    description=description,
                    cover_url=None,
                    source="wattpad",
                    external_id=external_id or _short(url),
                    source_url=url,
                    genres=[],
                    tags=tags,
                    metadata_available=bool(description or tags),
                    source_domain="wattpad.com",
                    discovery_provider="direct",
                    metadata_provenance="publisher/author description",
                    source_urls=[url],
                    review_snippets=[],  # Requires JS
                )
            )
        except Exception as exc:
            logger.warning("WattpadAdapter extraction failed for %s: %s", url, exc)
        return candidates


# ======================================================================
# Review / Recommendation Blog Adapters
# ======================================================================

class FantasyBookReviewAdapter(BaseSourceAdapter):
    """Adapter for Fantasy Book Review (fantasybookreview.co.uk)."""

    name = "fantasybookreview"
    supported_domains = ("fantasybookreview.co.uk",)

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        candidates: list[ExternalCandidate] = []
        try:
            soup = BeautifulSoup(html, "html.parser")
            # Look for book review articles
            for article in soup.select("article.review, .review-post, .book-review"):
                title_elem = article.select_one("h1, h2.entry-title, .book-title")
                if not title_elem:
                    continue
                title = title_elem.get_text(strip=True)
                if not title or len(title) > 200:
                    continue

                author_elem = article.select_one(".author, .book-author, [itemprop=author]")
                author = author_elem.get_text(strip=True) if author_elem else None

                desc_elem = article.select_one(".entry-content, .review-content, .description")
                description = desc_elem.get_text(strip=True)[:500] if desc_elem else None

                tags = []
                for tag_elem in article.select(".tags a, .categories a, .genre"):
                    tag_text = tag_elem.get_text(strip=True)
                    if tag_text and tag_text not in tags:
                        tags.append(tag_text)

                review_snippets = []
                for review_elem in article.select(".review-text, .verdict, .summary"):
                    text = review_elem.get_text(strip=True)
                    if text and len(text) > 20:
                        snippet = _review_snippet(text, "fantasybookreview.co.uk", url, title)
                        if snippet:
                            review_snippets.append(snippet)

                candidates.append(
                    ExternalCandidate(
                        candidate_id=f"fantasybookreview:{_slug(title)}:{_short(url)}",
                        title=title,
                        author=author,
                        description=description,
                        cover_url=None,
                        source="fantasybookreview",
                        external_id=_short(url),
                        source_url=url,
                        genres=[],
                        tags=tags,
                        metadata_available=bool(description or tags),
                        source_domain="fantasybookreview.co.uk",
                        discovery_provider="direct",
                        metadata_provenance="independent reviewer opinion",
                        source_urls=[url],
                        review_snippets=review_snippets,
                    )
                )
        except Exception as exc:
            logger.warning("FantasyBookReviewAdapter extraction failed for %s: %s", url, exc)
        return candidates


class RFantasyAdapter(BaseSourceAdapter):
    """Adapter for r/Fantasy recommendation threads (via old.reddit.com or similar).

    Note: This adapter only works for publicly accessible static pages.
    Reddit's terms restrict automated access. This is included for
    completeness but should only be used with explicit permission.
    """

    name = "rfantasy"
    supported_domains = ("reddit.com", "old.reddit.com")
    supported_path_prefixes = ("/r/Fantasy/", "/r/ProgressionFantasy/")

    def is_available(self) -> bool:
        # Reddit access requires explicit OAuth - disabled by default
        return False

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        # Not implemented - requires OAuth
        return []


# ======================================================================
# Auto-register all adapters
# ======================================================================

def _register_site_adapters() -> None:
    """Register all site-specific adapters."""
    register_adapter(RoyalRoadAdapter())
    register_adapter(ScribbleHubAdapter())
    register_adapter(WattpadAdapter())
    register_adapter(FantasyBookReviewAdapter())
    register_adapter(RFantasyAdapter())


_register_site_adapters()