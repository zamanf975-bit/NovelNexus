
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
import logging

from backend.core.config import settings
from backend.core.database import engine
from backend.core.http_logging import install_request_logging
from backend.core.logging_config import configure_logging, get_logger
from backend.core.rate_limit import add_rate_limit_headers

from backend.api.auth import router as auth_router
from backend.api.profile import router as profile_router
from backend.api.books import router as books_router
from backend.api.library import router as library_router
from backend.api.recommendations import router as recommendations_router

configure_logging()
logger = get_logger("novelnexus.backend")

app = FastAPI(
    title=settings.app_name,
    description="AI-powered personalized novel discovery platform.",
    version="0.1.0",
)
install_request_logging(app)

# Browser CORS (Phase N1): the Next.js frontend runs on a different origin
# and calls this API directly with an Authorization: Bearer header, which
# browsers block without CORS headers. The Streamlit frontend never needed
# this (server-to-server). Origins are an explicit env-configured allowlist
# (settings.cors_allow_origins); credentials stay disabled because auth is
# bearer-header based, not cookie based. No route/schema behavior changes.
_cors_origins = [
    origin.strip()
    for origin in settings.cors_allow_origins.split(",")
    if origin.strip()
]
if _cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

# Add rate limit headers to responses
@app.middleware("http")
async def rate_limit_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    add_rate_limit_headers(response, request)
    return response

# Register API routers
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(books_router)
app.include_router(library_router)
app.include_router(recommendations_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to NovelNexus API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
    }


@app.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "database": "connected",
            "status": "healthy",
        }

    except SQLAlchemyError:
        logger.exception("Database operation failed operation=health_check")
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )
 