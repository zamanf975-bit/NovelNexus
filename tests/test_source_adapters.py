"""Tests for source adapter registry and site-specific adapters."""

import pytest

from backend.services.source_adapters import (
    BaseSourceAdapter,
    get_adapter_for_url,
    get_all_adapters,
    register_adapter,
    clear_registry,
)
from backend.services.site_adapters import (
    RoyalRoadAdapter,
    ScribbleHubAdapter,
    WattpadAdapter,
    FantasyBookReviewAdapter,
    RFantasyAdapter,
)
from backend.services.external_book_source import ExternalCandidate


class TestAdapter(BaseSourceAdapter):
    name = "test_adapter"
    supported_domains = ("test.example.com",)

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        return [
            ExternalCandidate(
                candidate_id="test:1",
                title="Test Book",
                author="Test Author",
                description="Test description",
                cover_url=None,
                source="test",
                external_id="1",
                source_url=url,
                genres=[],
                tags=["Fantasy"],
                metadata_available=True,
                source_domain="test.example.com",
                discovery_provider="direct",
                metadata_provenance="test",
                source_urls=[url],
                review_snippets=[],
            )
        ]

    def is_available(self) -> bool:
        return True


def test_adapter_registry_basic():
    clear_registry()
    adapter = TestAdapter()
    register_adapter(adapter)

    adapters = get_all_adapters()
    assert len(adapters) >= 1
    assert any(a.name == "test_adapter" for a in adapters)

    # Test can_handle
    assert adapter.can_handle("https://test.example.com/page")
    assert not adapter.can_handle("https://other.example.com/page")

    clear_registry()


def test_get_adapter_for_url():
    clear_registry()
    adapter = TestAdapter()
    register_adapter(adapter)

    # Should find our adapter
    found = get_adapter_for_url("https://test.example.com/page")
    assert found is not None
    assert found.name == "test_adapter"

    # Should not find for other domain
    found = get_adapter_for_url("https://other.example.com/page")
    assert found is None

    clear_registry()


def test_royalroad_adapter_can_handle():
    adapter = RoyalRoadAdapter()
    assert adapter.can_handle("https://www.royalroad.com/fiction/12345")
    assert adapter.can_handle("https://royalroad.com/fiction/12345/some-title")
    assert not adapter.can_handle("https://www.royalroad.com/user/123")
    assert not adapter.can_handle("https://other.com/fiction/123")


def test_scribblehub_adapter_can_handle():
    adapter = ScribbleHubAdapter()
    assert adapter.can_handle("https://www.scribblehub.com/series/12345")
    assert adapter.can_handle("https://scribblehub.com/series/12345/some-title")
    assert not adapter.can_handle("https://www.scribblehub.com/forum/")


def test_wattpad_adapter_can_handle():
    adapter = WattpadAdapter()
    assert adapter.can_handle("https://www.wattpad.com/story/12345")
    assert adapter.can_handle("https://wattpad.com/story/12345/some-title")
    assert not adapter.can_handle("https://www.wattpad.com/user/123")


def test_fantasybookreview_adapter_can_handle():
    adapter = FantasyBookReviewAdapter()
    assert adapter.can_handle("https://fantasybookreview.co.uk/review/some-book")
    assert not adapter.can_handle("https://other.com/review/")


def test_rfantasy_adapter_not_available():
    adapter = RFantasyAdapter()
    assert adapter.can_handle("https://www.reddit.com/r/Fantasy/comments/12345")
    assert adapter.can_handle("https://old.reddit.com/r/ProgressionFantasy/comments/12345")
    assert not adapter.is_available()  # Requires OAuth


def test_royalroad_adapter_extract():
    adapter = RoyalRoadAdapter()
    html = """
    <html><body>
    <h1 class="fic-title">A Map of Magic</h1>
    <div class="fic-author"><a href="/author/1">Jane Author</a></div>
    <div class="description">A clever protagonist with a detailed magic system.</div>
    <div class="tags"><a>Fantasy</a><a>Progression</a></div>
    <div class="review-content">Loved the magic system and pacing!</div>
    </body></html>
    """
    url = "https://www.royalroad.com/fiction/12345/a-map-of-magic"
    candidates = adapter.extract(url, html)

    assert len(candidates) == 1
    c = candidates[0]
    assert c.title == "A Map of Magic"
    assert c.author == "Jane Author"
    assert "clever protagonist" in c.description
    assert "Fantasy" in c.tags
    assert "Progression" in c.tags
    assert len(c.review_snippets) == 1
    assert c.review_snippets[0]["source"] == "royalroad.com"
    assert "magic system" in c.review_snippets[0]["text"]


def test_scribblehub_adapter_extract():
    adapter = ScribbleHubAdapter()
    html = """
    <html><body>
    <h1 id="fic_title">Mother of Learning</h1>
    <div class="auth_name_fic"><a href="/user/1">nobody103</a></div>
    <div id="synopsis">A time-loop academy fantasy.</div>
    <div class="tags"><a>Fantasy</a><a>Time Loop</a></div>
    <div class="review_text">Great character development.</div>
    </body></html>
    """
    url = "https://www.scribblehub.com/series/12345/mother-of-learning"
    candidates = adapter.extract(url, html)

    assert len(candidates) == 1
    c = candidates[0]
    assert c.title == "Mother of Learning"
    assert c.author == "nobody103"
    assert "time-loop" in c.description
    assert "Fantasy" in c.tags
    assert "Time Loop" in c.tags


def test_wattpad_adapter_extract():
    adapter = WattpadAdapter()
    html = """
    <html><body>
    <h1 data-title="The Paper Kingdom">The Paper Kingdom</h1>
    <span class="author-name">John Writer</span>
    <div class="description">A fantasy novel with political themes.</div>
    <div class="tags"><a>Fantasy</a><a>Political</a></div>
    </body></html>
    """
    url = "https://www.wattpad.com/story/12345/the-paper-kingdom"
    candidates = adapter.extract(url, html)

    assert len(candidates) == 1
    c = candidates[0]
    assert c.title == "The Paper Kingdom"
    assert c.author == "John Writer"
    assert "political themes" in c.description
    assert "Fantasy" in c.tags
    assert "Political" in c.tags


def test_fantasybookreview_adapter_extract():
    adapter = FantasyBookReviewAdapter()
    html = """
    <html><body>
    <article class="review">
    <h2 class="entry-title">Nation of Souls Review</h2>
    <span class="book-author">Author Name</span>
    <div class="entry-content">A fantasy with deep worldbuilding.</div>
    <div class="tags"><a>Fantasy</a><a>Epic</a></div>
    <div class="verdict">Highly recommended for fantasy fans.</div>
    </article>
    </body></html>
    """
    url = "https://fantasybookreview.co.uk/review/nation-of-souls"
    candidates = adapter.extract(url, html)

    assert len(candidates) == 1
    c = candidates[0]
    assert c.title == "Nation of Souls Review"
    assert c.author == "Author Name"
    assert "deep worldbuilding" in c.description
    assert "Fantasy" in c.tags
    assert "Epic" in c.tags
    assert len(c.review_snippets) == 1
    assert c.review_snippets[0]["source"] == "fantasybookreview.co.uk"
    assert "recommended" in c.review_snippets[0]["text"]


def test_adapter_registration_on_import():
    """Verify that site adapters are auto-registered on import."""
    clear_registry()
    # Re-import to trigger registration
    import importlib
    import backend.services.site_adapters as site_adapters
    importlib.reload(site_adapters)

    adapters = get_all_adapters()
    names = {a.name for a in adapters}
    assert "royalroad" in names
    assert "scribblehub" in names
    assert "wattpad" in names
    assert "fantasybookreview" in names
    assert "rfantasy" in names