"""Safe HTTP request logging for the FastAPI application."""

import logging
import time

from fastapi import FastAPI, Request

from backend.core.logging_config import get_logger


logger = get_logger("novelnexus.backend.http")
_INSTALLED_ATTRIBUTE = "_novelnexus_http_logging_installed"


def install_request_logging(app: FastAPI) -> None:
    """Log route templates, status, and duration without request data."""
    if getattr(app.state, _INSTALLED_ATTRIBUTE, False):
        return

    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        started_at = time.perf_counter()
        method = request.method

        def endpoint_name() -> str:
            route = request.scope.get("route")
            return getattr(route, "path", "<unmatched>")

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - started_at) * 1000
            logger.exception(
                "Unhandled HTTP request method=%s endpoint=%s status=500 duration_ms=%.2f",
                method,
                endpoint_name(),
                duration_ms,
            )
            raise

        duration_ms = (time.perf_counter() - started_at) * 1000
        logger.info(
            "HTTP request completed method=%s endpoint=%s status=%d duration_ms=%.2f",
            method,
            endpoint_name(),
            response.status_code,
            duration_ms,
        )
        return response

    setattr(app.state, _INSTALLED_ATTRIBUTE, True)
