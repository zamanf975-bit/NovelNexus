"""Security utilities for safe external HTTP requests.

Provides SSRF protection, redirect validation, response size limits,
and content-type validation for web discovery operations.
"""

from __future__ import annotations

import ipaddress
import logging
import socket
import ssl
from typing import Final
from urllib.parse import urlparse

import requests

from backend.core.logging_config import get_logger

logger = get_logger("novelnexus.backend.web_security")

# Test mode flag - allows bypassing DNS resolution for local tests
_TEST_MODE: bool = False


def set_test_mode(enabled: bool) -> None:
    """Enable or disable test mode (bypasses DNS resolution)."""
    global _TEST_MODE
    _TEST_MODE = enabled


def is_test_mode() -> bool:
    return _TEST_MODE

# Maximum response size in bytes (1 MB)
MAX_RESPONSE_BYTES: Final[int] = 1_048_576

# Maximum redirect hops
MAX_REDIRECTS: Final[int] = 5

# Permitted content types for HTML extraction
ALLOWED_CONTENT_TYPES: Final[tuple[str, ...]] = (
    "text/html",
    "application/xhtml+xml",
)

# Private/reserved IP ranges that must be blocked (SSRF protection)
# Based on RFC 1918, RFC 3927, RFC 6598, RFC 5735, RFC 6890
_PRIVATE_IP_NETWORKS: Final[tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]] = (
    ipaddress.ip_network("127.0.0.0/8"),       # Loopback
    ipaddress.ip_network("10.0.0.0/8"),        # Private Class A
    ipaddress.ip_network("172.16.0.0/12"),     # Private Class B
    ipaddress.ip_network("192.168.0.0/16"),    # Private Class C
    ipaddress.ip_network("169.254.0.0/16"),    # Link-local
    ipaddress.ip_network("100.64.0.0/10"),     # Carrier-grade NAT (RFC 6598)
    ipaddress.ip_network("0.0.0.0/8"),         # "This" network
    ipaddress.ip_network("224.0.0.0/4"),       # Multicast
    ipaddress.ip_network("240.0.0.0/4"),       # Reserved
    ipaddress.ip_network("255.255.255.255/32"),# Broadcast
    # IPv6 equivalents
    ipaddress.ip_network("::1/128"),           # Loopback
    ipaddress.ip_network("fe80::/10"),         # Link-local
    ipaddress.ip_network("fc00::/7"),          # Unique local (ULA)
    ipaddress.ip_network("ff00::/8"),          # Multicast
    ipaddress.ip_network("::/128"),            # Unspecified
    ipaddress.ip_network("::ffff:0:0/96"),     # IPv4-mapped
    ipaddress.ip_network("2001:db8::/32"),     # Documentation
    ipaddress.ip_network("2001:10::/28"),      # ORCHID
    ipaddress.ip_network("2001:20::/28"),      # ORCHIDv2
)

# Cloud metadata service IPs that must be blocked
_CLOUD_METADATA_IPS: Final[tuple[str, ...]] = (
    "169.254.169.254",  # AWS, GCP, Azure, DigitalOcean, etc.
    "169.254.170.2",    # AWS ECS metadata
    "100.100.100.200",  # Alibaba Cloud metadata
    "169.254.169.253",  # Some cloud metadata (OpenStack)
)

# Hostnames that resolve to internal addresses
_LOCAL_HOSTNAMES: Final[tuple[str, ...]] = (
    "localhost",
    "localhost.localdomain",
    "localhost6.localdomain6",
    "ip6-localhost",
    "ip6-loopback",
)


class SecurityError(Exception):
    """Raised when a security validation fails."""

    def __init__(self, message: str, url: str | None = None, detail: str | None = None):
        super().__init__(message)
        self.url = url
        self.detail = detail


def is_private_ip(ip_str: str) -> bool:
    """Check if an IP address is in a private/reserved range."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    for network in _PRIVATE_IP_NETWORKS:
        if ip in network:
            return True
    return False


def is_cloud_metadata_ip(ip_str: str) -> bool:
    """Check if an IP is a known cloud metadata service address."""
    return ip_str in _CLOUD_METADATA_IPS


def is_local_hostname(hostname: str) -> bool:
    """Check if a hostname is a known local/loopback name."""
    return hostname.lower().rstrip(".") in _LOCAL_HOSTNAMES


def resolve_and_validate_hostname(hostname: str) -> list[str]:
    """Resolve a hostname and validate all returned IPs.

    Returns list of valid public IP addresses.
    Raises SecurityError if any IP is private/reserved or resolution fails.
    """
    # In test mode, return a dummy public IP for any hostname
    if _TEST_MODE:
        return ["8.8.8.8"]

    try:
        # Get all IP addresses (IPv4 and IPv6)
        _, _, ips = socket.gethostbyname_ex(hostname)
    except socket.gaierror as exc:
        raise SecurityError(
            f"DNS resolution failed for {hostname}", detail=str(exc)
        ) from exc

    if not ips:
        raise SecurityError(f"No IP addresses found for {hostname}")

    valid_ips = []
    for ip in ips:
        if is_private_ip(ip):
            raise SecurityError(
                f"Hostname {hostname} resolves to private/reserved IP {ip}",
                detail="SSRF protection: private IP blocked",
            )
        if is_cloud_metadata_ip(ip):
            raise SecurityError(
                f"Hostname {hostname} resolves to cloud metadata IP {ip}",
                detail="SSRF protection: cloud metadata IP blocked",
            )
        valid_ips.append(ip)

    return valid_ips


def validate_url_security(url: str) -> urlparse:
    """Validate a URL for SSRF and other security concerns.

    Returns the parsed URL if valid.
    Raises SecurityError if validation fails.
    """
    try:
        parsed = urlparse(url)
    except Exception as exc:
        raise SecurityError(f"Invalid URL: {url}", url=url, detail=str(exc)) from exc

    if parsed.scheme not in ("http", "https"):
        raise SecurityError(f"Unsupported URL scheme: {parsed.scheme}", url=url)

    hostname = parsed.hostname
    if not hostname:
        raise SecurityError(f"URL has no hostname: {url}", url=url)

    # Block localhost and local hostnames
    if is_local_hostname(hostname):
        raise SecurityError(
            f"Local hostname blocked: {hostname}", url=url, detail="SSRF protection"
        )

    # Resolve and validate IP addresses
    try:
        valid_ips = resolve_and_validate_hostname(hostname)
    except SecurityError:
        raise
    except Exception as exc:
        raise SecurityError(
            f"Hostname validation failed for {hostname}", url=url, detail=str(exc)
        ) from exc

    if not valid_ips:
        raise SecurityError(
            f"No valid public IPs for {hostname}", url=url
        )

    return parsed


class SafeResponseIterator:
    """Streaming response iterator with size limit enforcement."""

    def __init__(self, response: requests.Response, max_bytes: int = MAX_RESPONSE_BYTES):
        self._response = response
        self._max_bytes = max_bytes
        self._bytes_read = 0
        self._content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        self._closed = False

    def __iter__(self):
        return self

    def __next__(self) -> bytes:
        if self._closed:
            raise StopIteration

        chunk = next(self._response.iter_content(chunk_size=8192), None)
        if chunk is None:
            self._close()
            raise StopIteration

        self._bytes_read += len(chunk)
        if self._bytes_read > self._max_bytes:
            self._close()
            raise SecurityError(
                f"Response exceeds maximum size of {self._max_bytes} bytes",
                url=self._response.url,
                detail=f"Read {self._bytes_read} bytes before cutoff",
            )

        return chunk

    def _close(self) -> None:
        if not self._closed:
            self._response.close()
            self._closed = True

    def close(self) -> None:
        self._close()

    @property
    def content_type(self) -> str:
        return self._content_type

    @property
    def bytes_read(self) -> int:
        return self._bytes_read

    def read_all(self) -> bytes:
        """Read entire response into memory (up to max_bytes)."""
        chunks = []
        for chunk in self:
            chunks.append(chunk)
        return b"".join(chunks)


def validate_content_type(content_type: str, allowed: tuple[str, ...] = ALLOWED_CONTENT_TYPES) -> bool:
    """Check if content type is allowed."""
    ct = content_type.split(";")[0].strip().lower()
    return ct in allowed


class ValidatedSession:
    """requests.Session subclass with security validation built in."""

    def __init__(
        self,
        max_redirects: int = MAX_REDIRECTS,
        max_bytes: int = MAX_RESPONSE_BYTES,
        timeout: int = 10,
        user_agent: str = "NovelNexus/1.0 (+https://novelnexus.local)",
    ):
        self._session = requests.Session()
        self._max_redirects = max_redirects
        self._max_bytes = max_bytes
        self._timeout = timeout
        self._user_agent = user_agent
        self._redirect_count = 0
        self._original_url: str | None = None
        self._final_url: str | None = None

    def get(self, url: str, **kwargs) -> SafeResponseIterator:
        """Perform a secure GET request with redirect validation."""
        self._redirect_count = 0
        self._original_url = url
        self._final_url = None

        # Initial URL validation
        validate_url_security(url)

        # Prepare request
        headers = kwargs.pop("headers", {})
        headers.setdefault("User-Agent", self._user_agent)
        timeout = kwargs.pop("timeout", self._timeout)

        # Disable automatic redirects - we handle them manually
        allow_redirects = kwargs.pop("allow_redirects", False)

        response = self._session.get(
            url,
            headers=headers,
            timeout=timeout,
            allow_redirects=allow_redirects,
            stream=True,  # Stream to enforce size limits
            **kwargs,
        )

        # Handle redirects manually
        while response.is_redirect and self._redirect_count < self._max_redirects:
            self._redirect_count += 1
            location = response.headers.get("Location")
            if not location:
                break

            # Resolve relative redirects
            from urllib.parse import urljoin
            next_url = urljoin(response.url, location)

            # Validate each redirect destination
            try:
                validate_url_security(next_url)
            except SecurityError:
                response.close()
                raise

            response.close()
            response = self._session.get(
                next_url,
                headers=headers,
                timeout=timeout,
                allow_redirects=False,
                stream=True,
            )

        if self._redirect_count >= self._max_redirects and response.is_redirect:
            response.close()
            raise SecurityError(
                f"Too many redirects ({self._max_redirects})",
                url=url,
                detail="Redirect limit exceeded",
            )

        self._final_url = response.url

        # Validate content type
        content_type = response.headers.get("Content-Type", "")
        if not validate_content_type(content_type):
            response.close()
            raise SecurityError(
                f"Unsupported content type: {content_type}",
                url=self._final_url,
                detail=f"Allowed types: {ALLOWED_CONTENT_TYPES}",
            )

        return SafeResponseIterator(response, self._max_bytes)

    @property
    def final_url(self) -> str | None:
        return self._final_url

    @property
    def redirect_count(self) -> int:
        return self._redirect_count

    def close(self) -> None:
        self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def make_safe_request(
    url: str,
    timeout: int = 10,
    max_bytes: int = MAX_RESPONSE_BYTES,
    user_agent: str = "NovelNexus/1.0 (+https://novelnexus.local)",
) -> tuple[str, str]:
    """Convenience function for a single secure GET request.

    Returns (final_url, response_text).
    Raises SecurityError on any validation failure.
    """
    with ValidatedSession(timeout=timeout, max_bytes=max_bytes, user_agent=user_agent) as session:
        iterator = session.get(url)
        try:
            content = iterator.read_all()
        finally:
            iterator.close()

    final_url = session.final_url or url
    return final_url, content.decode("utf-8", errors="replace")


# Backwards compatibility: the old _fetch signature
def fetch_html_safe(
    url: str,
    timeout: int = 10,
    max_bytes: int = MAX_RESPONSE_BYTES,
    user_agent: str = "NovelNexus/1.0 (+https://novelnexus.local)",
) -> str | None:
    """Fetch HTML from a URL with full security validation.

    Returns HTML text on success, None on any validation/network error.
    Never raises - logs warnings instead.
    """
    try:
        final_url, html = make_safe_request(url, timeout=timeout, max_bytes=max_bytes, user_agent=user_agent)
        return html
    except SecurityError as exc:
        logger.warning(
            "Secure fetch blocked request_id=%s url=%s reason=%s detail=%s",
            "unknown",  # request_id not available here
            exc.url or url,
            str(exc),
            exc.detail or "no detail",
        )
        return None
    except requests.Timeout:
        logger.warning(
            "Secure fetch timeout request_id=%s url=%s",
            "unknown",
            url,
        )
        return None
    except Exception as exc:
        logger.warning(
            "Secure fetch error request_id=%s url=%s error_type=%s",
            "unknown",
            url,
            type(exc).__name__,
        )
        return None