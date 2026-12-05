"""Lightweight in-memory rate limiter for public demo protection.

Implements sliding window rate limiting with per-IP and per-user keys.
No external dependencies; suitable for single-process deployment.
"""

from __future__ import annotations

import time
import threading
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse

from backend.api.deps import get_current_user
from database.models.user import User


@dataclass(frozen=True)
class RateLimitConfig:
    """Configuration for a rate limit rule."""
    requests: int
    window_seconds: int
    key_prefix: str


# Default rate limit configurations for public demo
# These can be overridden via environment variables if needed
DEFAULT_RATE_LIMITS = {
    "auth_register": RateLimitConfig(requests=5, window_seconds=300, key_prefix="reg"),
    "auth_login": RateLimitConfig(requests=10, window_seconds=300, key_prefix="login"),
    "recommendations_search": RateLimitConfig(requests=20, window_seconds=60, key_prefix="rec"),
}


class InMemoryRateLimiter:
    """Thread-safe sliding window rate limiter using in-memory storage.

    Uses a fixed-window approximation with periodic cleanup for simplicity.
    Suitable for single-process deployments with moderate traffic.
    """

    def __init__(self):
        self._buckets: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.RLock()
        self._last_cleanup = time.time()
        self._cleanup_interval = 60  # seconds

    def _cleanup_expired(self, now: float) -> None:
        """Remove expired entries to prevent memory growth."""
        if now - self._last_cleanup < self._cleanup_interval:
            return
        cutoff = now - 3600  # Keep max 1 hour of history
        with self._lock:
            for key in list(self._buckets.keys()):
                timestamps = self._buckets[key]
                # Remove timestamps older than 1 hour
                while timestamps and timestamps[0] < cutoff:
                    timestamps.pop(0)
                if not timestamps:
                    del self._buckets[key]
            self._last_cleanup = now

    def check_limit(
        self,
        identifier: str,
        config: RateLimitConfig,
        *,
        current_time: Optional[float] = None,
    ) -> tuple[bool, dict]:
        """Check if the identifier is within rate limits.

        Returns:
            Tuple of (allowed: bool, headers: dict with rate limit info)
        """
        now = current_time or time.time()
        self._cleanup_expired(now)

        window_start = now - config.window_seconds
        key = f"{config.key_prefix}:{identifier}"

        with self._lock:
            timestamps = self._buckets[key]
            # Count requests in current window
            recent = [ts for ts in timestamps if ts >= window_start]
            current_count = len(recent)

            # Prepare headers
            remaining = max(0, config.requests - current_count - 1)
            reset_time = int(now + config.window_seconds)

            headers = {
                "X-RateLimit-Limit": str(config.requests),
                "X-RateLimit-Remaining": str(remaining),
                "X-RateLimit-Reset": str(reset_time),
            }

            if current_count >= config.requests:
                # Rate limited - find oldest request to calculate retry-after
                if recent:
                    oldest = min(recent)
                    retry_after = int(oldest + config.window_seconds - now) + 1
                    headers["Retry-After"] = str(max(1, retry_after))
                return False, headers

            # Allow - add current request
            timestamps.append(now)
            # Keep only recent timestamps (cleanup handles older ones)
            self._buckets[key] = recent + [now]
            return True, headers


# Global rate limiter instance
_rate_limiter = InMemoryRateLimiter()


def get_client_identifier(request: Request, user_id: Optional[int] = None) -> str:
    """Extract a client identifier for rate limiting.

    Uses X-Forwarded-For if available (for reverse proxy), otherwise client host.
    Falls back to user_id for authenticated endpoints.
    """
    # Check for forwarded IP (Cloudflare tunnel, etc.)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Take the first IP in the chain (original client)
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"

    if user_id is not None:
        return f"user:{user_id}"
    return f"ip:{ip}"


def rate_limit_dependency(config: RateLimitConfig, user_id: Optional[int] = None):
    """Create a FastAPI dependency for rate limiting."""
    async def dependency(request: Request) -> None:
        identifier = get_client_identifier(request, user_id)
        allowed, headers = _rate_limiter.check_limit(identifier, config)
        if not allowed:
            # Build response with rate limit headers
            retry_after = headers.get("Retry-After", str(config.window_seconds))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Rate limit exceeded. Maximum {config.requests} requests "
                    f"per {config.window_seconds} seconds. Try again in {retry_after}s."
                ),
                headers=headers,
            )
        # Add rate limit headers to request state for response middleware
        request.state.rate_limit_headers = headers
    return dependency


def add_rate_limit_headers(response, request: Request) -> None:
    """Add rate limit headers to response if available."""
    if hasattr(request.state, "rate_limit_headers"):
        for key, value in request.state.rate_limit_headers.items():
            response.headers[key] = value


# Convenience functions for common endpoints
def get_register_rate_limit():
    """Rate limit for registration: 5 requests per 5 minutes per IP."""
    return rate_limit_dependency(DEFAULT_RATE_LIMITS["auth_register"])


def get_login_rate_limit():
    """Rate limit for login: 10 requests per 5 minutes per IP."""
    return rate_limit_dependency(DEFAULT_RATE_LIMITS["auth_login"])


async def get_recommendations_search_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> None:
    """Rate limit for recommendations search: 20 requests per minute per user."""
    # This is a combined dependency - it needs the user from get_current_user
    identifier = get_client_identifier(request, current_user.id)
    allowed, headers = _rate_limiter.check_limit(
        identifier, DEFAULT_RATE_LIMITS["recommendations_search"]
    )
    if not allowed:
        retry_after = headers.get("Retry-After", str(DEFAULT_RATE_LIMITS["recommendations_search"].window_seconds))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Rate limit exceeded. Maximum {DEFAULT_RATE_LIMITS['recommendations_search'].requests} requests "
                f"per {DEFAULT_RATE_LIMITS['recommendations_search'].window_seconds} seconds. Try again in {retry_after}s."
            ),
            headers=headers,
        )
    request.state.rate_limit_headers = headers