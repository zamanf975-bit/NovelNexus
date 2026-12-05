"""Source adapter registry for extensible website extraction.

This module provides a plugin-like architecture for website-specific extraction.
Each adapter handles a specific set of domains and knows how to extract
book/review information from those sites.
"""

from __future__ import annotations

import abc
import logging
from dataclasses import dataclass, field
from typing import Final, Protocol

from backend.core.logging_config import get_logger
from backend.services.external_book_source import ExternalCandidate

logger = get_logger("novelnexus.backend.source_adapters")


class SourceAdapter(Protocol):
    """Protocol for source adapters.

    Each adapter implements extraction logic for a specific website or
    group of related websites. Adapters are registered in the registry
    and selected based on URL domain matching.
    """

    # Unique identifier for this adapter
    name: str

    # Domains this adapter supports (registrable domains, e.g., "example.com")
    supported_domains: tuple[str, ...]

    # Whether this adapter requires JavaScript rendering
    requires_javascript: bool = False

    # Optional: specific paths this adapter handles (if not all paths on domain)
    supported_path_prefixes: tuple[str, ...] = ()

    def can_handle(self, url: str) -> bool:
        """Check if this adapter can handle the given URL."""
        ...

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        """Extract book candidates from the page HTML.

        Returns a list of ExternalCandidate objects. May return empty list
        if no candidates found or extraction fails.
        """
        ...

    def is_available(self) -> bool:
        """Check if this adapter is available (e.g., has required API keys)."""
        ...


class BaseSourceAdapter(abc.ABC):
    """Base class for source adapters with common functionality."""

    name: str
    supported_domains: tuple[str, ...]
    requires_javascript: bool = False
    supported_path_prefixes: tuple[str, ...] = ()

    def can_handle(self, url: str) -> bool:
        """Check if this adapter can handle the given URL."""
        from urllib.parse import urlparse
        import tldextract

        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            registrable = tldextract.extract(url)
            registrable_domain = (
                f"{registrable.domain}.{registrable.suffix}".lower()
                if registrable.domain and registrable.suffix
                else ""
            )

            # Check registrable domain match
            for supported in self.supported_domains:
                supported_lower = supported.lower()
                # Match exact domain or registrable domain
                if domain == supported_lower or registrable_domain == supported_lower:
                    # Also check path prefix if specified
                    if self.supported_path_prefixes:
                        path = parsed.path
                        if not any(path.startswith(prefix) for prefix in self.supported_path_prefixes):
                            continue
                    return True
                # Also match subdomains of supported domain
                if domain.endswith("." + supported_lower) or registrable_domain.endswith("." + supported_lower):
                    if self.supported_path_prefixes:
                        path = parsed.path
                        if not any(path.startswith(prefix) for prefix in self.supported_path_prefixes):
                            continue
                    return True
        except Exception:
            pass
        return False

    @abc.abstractmethod
    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        """Extract book candidates from the page HTML."""
        ...

    def is_available(self) -> bool:
        """Check if this adapter is available."""
        return True


# Registry for source adapters
_ADAPTER_REGISTRY: list[BaseSourceAdapter] = []


def register_adapter(adapter: BaseSourceAdapter) -> None:
    """Register a source adapter."""
    _ADAPTER_REGISTRY.append(adapter)
    logger.info("Registered source adapter: %s (domains: %s)", adapter.name, adapter.supported_domains)


def get_adapter_for_url(url: str) -> BaseSourceAdapter | None:
    """Get the first adapter that can handle the given URL."""
    for adapter in _ADAPTER_REGISTRY:
        if adapter.can_handle(url) and adapter.is_available():
            return adapter
    return None


def get_all_adapters() -> list[BaseSourceAdapter]:
    """Get all registered adapters."""
    return list(_ADAPTER_REGISTRY)


def clear_registry() -> None:
    """Clear the adapter registry (for testing)."""
    _ADAPTER_REGISTRY.clear()


# Built-in generic HTML adapter (fallback for unknown sites)
class GenericHTMLAdapter(BaseSourceAdapter):
    """Generic adapter that uses the existing heuristic extraction.

    This is the fallback for any site that doesn't have a specific adapter.
    """

    name = "generic_html"
    supported_domains = ("*",)  # Match any domain (handled specially)

    def can_handle(self, url: str) -> bool:
        # Generic adapter handles any URL not matched by a specific adapter
        return True

    def extract(self, url: str, html: str) -> list[ExternalCandidate]:
        # This will be implemented by calling the existing _extract function
        # We'll wire this up in the discovery service
        return []


# Register the generic adapter (lowest priority)
_GENERIC_ADAPTER = GenericHTMLAdapter()


def _register_builtin_adapters() -> None:
    """Register built-in adapters."""
    register_adapter(_GENERIC_ADAPTER)


# Auto-register on import
_register_builtin_adapters()