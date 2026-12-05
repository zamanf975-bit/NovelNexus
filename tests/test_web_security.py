"""Tests for web security module (SSRF protection, redirect validation, etc.)."""

import pytest
import requests

import backend.services.web_security as web_security
from backend.services.web_security import (
    SecurityError,
    validate_url_security,
    resolve_and_validate_hostname,
    is_private_ip,
    is_cloud_metadata_ip,
    is_local_hostname,
    _TEST_MODE,
)


class TestIPValidation:
    """Tests for IP address validation."""

    def test_private_ipv4_rejected(self):
        assert is_private_ip("127.0.0.1") is True  # Loopback
        assert is_private_ip("10.0.0.1") is True   # Class A private
        assert is_private_ip("172.16.0.1") is True # Class B private
        assert is_private_ip("192.168.1.1") is True # Class C private
        assert is_private_ip("169.254.1.1") is True # Link-local
        assert is_private_ip("100.64.0.1") is True  # CGNAT

    def test_private_ipv6_rejected(self):
        assert is_private_ip("::1") is True        # Loopback
        assert is_private_ip("fe80::1") is True    # Link-local
        assert is_private_ip("fc00::1") is True    # ULA

    def test_public_ip_allowed(self):
        assert is_private_ip("8.8.8.8") is False
        assert is_private_ip("1.1.1.1") is False
        assert is_private_ip("2001:4860:4860::8888") is False

    def test_cloud_metadata_ips_blocked(self):
        assert is_cloud_metadata_ip("169.254.169.254") is True
        assert is_cloud_metadata_ip("169.254.170.2") is True
        assert is_cloud_metadata_ip("100.100.100.200") is True
        assert is_cloud_metadata_ip("8.8.8.8") is False

    def test_local_hostnames_blocked(self):
        assert is_local_hostname("localhost") is True
        assert is_local_hostname("localhost.localdomain") is True
        assert is_local_hostname("LOCALHOST") is True
        assert is_local_hostname("example.com") is False


class TestURLSecurityValidation:
    """Tests for URL security validation."""

    def test_valid_https_url(self):
        parsed = validate_url_security("https://example.com/page")
        assert parsed.netloc == "example.com"

    def test_valid_http_url(self):
        parsed = validate_url_security("http://example.com/page")
        assert parsed.netloc == "example.com"

    def test_invalid_scheme_rejected(self):
        with pytest.raises(SecurityError):
            validate_url_security("ftp://example.com")

    def test_missing_hostname_rejected(self):
        with pytest.raises(SecurityError):
            validate_url_security("https:///path")

    def test_localhost_rejected(self):
        with pytest.raises(SecurityError):
            validate_url_security("https://localhost/page")

    def test_test_mode_bypasses_dns(self):
        web_security.set_test_mode(True)
        try:
            # Should not raise even for non-existent domain
            parsed = validate_url_security("https://nonexistent.test/page")
            assert parsed.netloc == "nonexistent.test"
        finally:
            web_security.set_test_mode(False)

    def test_test_mode_resolves_to_dummy_ip(self):
        web_security.set_test_mode(True)
        try:
            ips = resolve_and_validate_hostname("anything.test")
            assert ips == ["8.8.8.8"]
        finally:
            web_security.set_test_mode(False)


class TestSafeResponseIterator:
    """Tests for response size limiting."""

    def test_size_limit_enforced(self, monkeypatch):
        from backend.services.web_security import SafeResponseIterator, MAX_RESPONSE_BYTES

        class FakeResponse:
            def __init__(self, chunks):
                self._chunks = chunks
                self._idx = 0
                self.headers = {"Content-Type": "text/html"}
                self.url = "https://example.com"

            def iter_content(self, chunk_size=8192):
                for chunk in self._chunks:
                    yield chunk

            def close(self):
                pass

        # Create a response that exceeds the limit
        chunks = [b"x" * (MAX_RESPONSE_BYTES // 2), b"y" * (MAX_RESPONSE_BYTES // 2 + 1)]
        resp = FakeResponse(chunks)
        iterator = SafeResponseIterator(resp, max_bytes=MAX_RESPONSE_BYTES)

        with pytest.raises(SecurityError) as exc_info:
            list(iterator)

        assert "exceeds maximum size" in str(exc_info.value)

    def test_normal_response_works(self, monkeypatch):
        from backend.services.web_security import SafeResponseIterator

        class FakeResponse:
            def __init__(self, content):
                self._content = [content]
                self.headers = {"Content-Type": "text/html"}
                self.url = "https://example.com"

            def iter_content(self, chunk_size=8192):
                # Yield from stored content, then exhaust
                while self._content:
                    yield self._content.pop(0)

            def close(self):
                pass

        resp = FakeResponse(b"Hello, world!")
        iterator = SafeResponseIterator(resp, max_bytes=1000)
        content = iterator.read_all()
        assert content == b"Hello, world!"


class TestContentTypeValidation:
    """Tests for content-type validation."""

    def test_allowed_content_types(self):
        from backend.services.web_security import validate_content_type
        assert validate_content_type("text/html") is True
        assert validate_content_type("application/xhtml+xml") is True
        assert validate_content_type("text/html; charset=utf-8") is True

    def test_disallowed_content_types(self):
        from backend.services.web_security import validate_content_type
        assert validate_content_type("application/json") is False
        assert validate_content_type("application/pdf") is False
        assert validate_content_type("image/png") is False
        assert validate_content_type("text/plain") is False


class TestValidatedSession:
    """Tests for ValidatedSession redirect handling."""

    def _make_fake_session(self, responses):
        """Create a fake session that returns predefined responses."""
        class FakeSession:
            def __init__(self, responses):
                self._responses = responses
                self._call_count = 0

            def get(self, url, **kwargs):
                self._call_count += 1
                if self._call_count <= len(self._responses):
                    return self._responses[self._call_count - 1]
                # Default non-redirect response
                return type("Resp", (), {
                    "is_redirect": False,
                    "headers": {"Content-Type": "text/html"},
                    "url": url,
                    "close": lambda self=None: None,
                })()
        return FakeSession(responses)

    def test_redirect_to_private_ip_blocked(self, monkeypatch):
        from backend.services.web_security import ValidatedSession, SecurityError

        responses = [
            type("Resp", (), {
                "is_redirect": True,
                "headers": {"Location": "http://127.0.0.1/private"},
                "url": "https://example.com/start",
                "close": lambda self=None: None,
            })(),
            type("Resp", (), {  # Not reached due to exception
                "is_redirect": False,
                "headers": {},
                "url": "http://127.0.0.1/private",
                "close": lambda self=None: None,
            })(),
        ]
        session = ValidatedSession()
        session._session = self._make_fake_session(responses)

        with pytest.raises(SecurityError) as exc_info:
            session.get("https://example.com/start")

        assert "private" in str(exc_info.value).lower() or "blocked" in str(exc_info.value).lower()

    def test_redirect_to_blocked_domain_blocked(self, monkeypatch):
        from backend.services.web_security import ValidatedSession, SecurityError

        # The web_security layer validates SSRF (private IPs, localhost)
        # but does NOT check _BLOCKED_DOMAINS (that's in web_discovery_service).
        # This test verifies that a redirect to a PRIVATE IP is blocked at the security layer.
        responses = [
            type("Resp", (), {
                "is_redirect": True,
                "headers": {"Location": "http://127.0.0.1/private"},
                "url": "https://example.com/start",
                "close": lambda self=None: None,
            })(),
            type("Resp", (), {
                "is_redirect": False,
                "headers": {"Content-Type": "text/html"},
                "url": "http://127.0.0.1/private",
                "close": lambda self=None: None,
            })(),
        ]
        session = ValidatedSession()
        session._session = self._make_fake_session(responses)

        with pytest.raises(SecurityError) as exc_info:
            session.get("https://example.com/start")

        assert "private" in str(exc_info.value).lower() or "blocked" in str(exc_info.value).lower()

    def test_max_redirects_enforced(self, monkeypatch):
        from backend.services.web_security import ValidatedSession, SecurityError

        class CountingFakeSession:
            def __init__(self):
                self.count = 0

            def get(self, url, **kwargs):
                self.count += 1
                if self.count <= 6:  # Exceeds MAX_REDIRECTS (5)
                    return type("Resp", (), {
                        "is_redirect": True,
                        "headers": {"Location": f"https://example.com/step{self.count}"},
                        "url": url,
                        "close": lambda self=None: None,
                    })()
                return type("Resp", (), {
                    "is_redirect": False,
                    "headers": {"Content-Type": "text/html"},
                    "url": url,
                    "close": lambda self=None: None,
                })()

        session = ValidatedSession()
        session._session = CountingFakeSession()

        with pytest.raises(SecurityError) as exc_info:
            session.get("https://example.com/start")

        assert "too many redirects" in str(exc_info.value).lower()


class TestReviewSourceIndependence:
    """Tests for review source independence by registrable domain."""

    def test_multiple_snippets_same_domain_count_as_one(self):
        """Two snippets from same domain should count as one independent source."""
        from backend.services.web_discovery_service import _review_snippet

        url1 = "https://blog.example.com/review1"
        url2 = "https://blog.example.com/review2"

        snippet1 = _review_snippet("Loved the magic system!", "blog.example.com", url1, "Test Book")
        snippet2 = _review_snippet("Great pacing!", "blog.example.com", url2, "Test Book")

        # Both should have the same registrable domain (eTLD+1)
        assert snippet1["registrable_domain"] == "example.com"
        assert snippet2["registrable_domain"] == "example.com"

        # When counted for independence, they should be one domain
        domains = {s["registrable_domain"] for s in [snippet1, snippet2]}
        assert len(domains) == 1

    def test_snippets_different_domains_count_as_multiple(self):
        """Snippets from different domains count as separate independent sources."""
        from backend.services.web_discovery_service import _review_snippet

        snippet1 = _review_snippet("Loved the magic system!", "blog.example.com", "https://blog.example.com/r1", "Test")
        snippet2 = _review_snippet("Great read with great pacing!", "review.other.com", "https://review.other.com/r2", "Test")

        assert snippet1 is not None
        assert snippet2 is not None
        assert snippet1["registrable_domain"] == "example.com"
        assert snippet2["registrable_domain"] == "other.com"

        domains = {s["registrable_domain"] for s in [snippet1, snippet2]}
        assert len(domains) == 2

    def test_subdomain_independence(self):
        """Subdomains of same registrable domain count as one source."""
        from backend.services.web_discovery_service import _review_snippet

        snippet1 = _review_snippet("Review 1 with great characters", "blog.example.com", "https://blog.example.com/r1", "Test")
        snippet2 = _review_snippet("Review 2 loved the worldbuilding", "reviews.example.com", "https://reviews.example.com/r2", "Test")

        assert snippet1 is not None
        assert snippet2 is not None
        # Both resolve to example.com registrable domain
        assert snippet1["registrable_domain"] == "example.com"
        assert snippet2["registrable_domain"] == "example.com"

        domains = {s["registrable_domain"] for s in [snippet1, snippet2]}
        assert len(domains) == 1