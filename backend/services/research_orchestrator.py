"""Deterministic live-research orchestrator (Phase L1).

Runs one recommendation request as: catalog retrieval (local DB) in
parallel with Open Library and Tavily live discovery, then merges,
deduplicates, hard-filters, scores, and explains candidates with
evidence-backed templated text. The database is one source among several,
never a gate: if the catalog has nothing eligible, live sources still run
within the configured deadline/credit budgets.

Guardrails:
- Disabled unless ``settings.live_research_enabled`` is set (checked by
  the caller). Tavily additionally requires ``tavily_enabled`` + API key.
- Tavily spend is ledger-controlled (see ``tavily_ledger``): every API
  call reserves exact billable credits first and settles afterwards.
- Optional LLM rerank is off by default, at most one call per request,
  skipped when quota/config is unavailable or the soft deadline passed.
  Any LLM failure leaves deterministic ordering untouched.
- Hard deadline: network legs are awaited only until
  ``live_research_hard_deadline_seconds``; whatever completed by then is
  returned with ``research_status="partial"``.
- No persistence: discovered candidates are returned ephemerally in L1
  (staging-only; catalog promotion arrives in a later phase).
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.logging_config import get_logger
from backend.services.external_book_source import (
    ExternalCandidate,
    get_request_id,
    search_openlibrary_many,
)
from backend.services.query_preferences import extract_query_exclusions, merge_content_to_avoid
from backend.services.recommendation_service import get_recommendation_context, get_recommendations
from backend.services.recommendation_scoring import score_external_candidate
from backend.services.work_dedupe import dedupe_ranked_items

logger = get_logger("novelnexus.backend.research_orchestrator")


def _norm(value: str | None) -> str:
    return " ".join((value or "").casefold().split())


def _external_item(
    candidate: ExternalCandidate,
    preferred_genres: list[str],
    preferences: dict,
) -> dict | None:
    """Score one external candidate; return a response item or None."""
    result = score_external_candidate(candidate, preferred_genres, preferences)
    if result.score <= 0:
        # Covers hard-constraint rejections and insufficient evidence.
        return None
    explanation_parts = []
    if result.matching_preferences:
        explanation_parts.append("Matches preferences: " + "; ".join(result.matching_preferences) + ".")
    if result.matching_evidence:
        explanation_parts.append("Evidence: " + "; ".join(result.matching_evidence) + ".")
    explanation_parts.append(
        f"Discovered via {candidate.discovery_provider or candidate.source}; "
        "not yet in the local catalog."
    )
    confidence = candidate.confidence_level if candidate.confidence_level in ("high", "medium", "low") else "unknown"
    return {
        "external_book": {
            "candidate_id": candidate.candidate_id,
            "title": candidate.title,
            "author": candidate.author,
            "description": candidate.description,
            "cover_url": candidate.cover_url,
            "source": candidate.source,
            "external_id": candidate.external_id,
            "source_url": candidate.source_url,
            "genres": candidate.genres,
            "tags": candidate.tags,
            "metadata_available": candidate.metadata_available,
            "source_domain": candidate.source_domain,
            "discovery_provider": candidate.discovery_provider,
            "metadata_provenance": candidate.metadata_provenance,
            "source_urls": candidate.source_urls,
            "review_source_domains": list(
                {
                    s.get("registrable_domain") or s.get("source")
                    for s in candidate.review_snippets
                    if isinstance(s, dict) and (s.get("registrable_domain") or s.get("source"))
                }
            ),
            "review_count": len(candidate.review_snippets),
        },
        "score": round(float(result.score), 2),
        "explanation": " ".join(explanation_parts),
        "matching_preferences": list(result.matching_preferences),
        "matching_genres": list(result.matching_genres),
        "matching_evidence": list(result.matching_evidence),
        "evidence_confidence": confidence,
        "relevance_score": round(float(result.score), 2),
    }


def _llm_rerank(items: list[dict]) -> list[dict]:
    """Best-effort single-call LLM rerank. Never raises; never invents ids."""
    provider = None
    url = model = api_key = None
    if settings.ai_groq_api_key:
        provider = "groq"
        url = "https://api.groq.com/openai/v1/chat/completions"
        model = settings.ai_groq_model
        api_key = settings.ai_groq_api_key
    elif settings.openrouter_api_key:
        provider = "openrouter"
        url = "https://openrouter.ai/api/v1/chat/completions"
        model = settings.openrouter_model
        api_key = settings.openrouter_api_key
    if not provider or not api_key:
        return items

    def _item_id(item: dict, index: int) -> str:
        external = item.get("external_book") or {}
        if external.get("candidate_id"):
            return str(external["candidate_id"])
        book = item.get("book")
        book_id = book.get("id") if isinstance(book, dict) else getattr(book, "id", index)
        return f"book:{book_id}"

    def _item_title(item: dict) -> str:
        external = item.get("external_book") or {}
        if external.get("title"):
            return str(external["title"])
        book = item.get("book")
        title = book.get("title") if isinstance(book, dict) else getattr(book, "title", None)
        return str(title or "?")

    listing = []
    for idx, item in enumerate(items):
        listing.append(f"{_item_id(item, idx)}: {_item_title(item)}")
    prompt = (
        "Order these novel candidates by relevance to the reader's request. "
        "Return ONLY JSON: {\"order\": [\"candidate-id\", ...]} using exactly "
        "the ids listed.\n" + "\n".join(listing)
    )
    try:
        response = requests.post(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": 200,
            },
            timeout=5,
        )
        if response.status_code >= 400:
            return items
        content = response.json()["choices"][0]["message"]["content"]
        order = json.loads(content).get("order") or []
    except Exception as exc:  # provider/shape failures degrade silently
        logger.info(
            "Live research request_id=%s stage=llm_rerank skipped=error error_type=%s",
            get_request_id(),
            type(exc).__name__,
        )
        return items
    by_id = {_item_id(item, idx): item for idx, item in enumerate(items)}
    reranked: list[dict] = []
    seen: set[str] = set()
    for candidate_id in order:
        item = by_id.get(str(candidate_id))
        if item is not None and str(candidate_id) not in seen:
            reranked.append(item)
            seen.add(str(candidate_id))
    reranked.extend(item for idx, item in enumerate(items) if _item_id(item, idx) not in seen)
    return reranked


def run_live_research(
    db: Session,
    user_id: int,
    query: str,
    limit: int = 10,
    *,
    query_soft_preferences: dict | None = None,
) -> dict:
    """Run catalog + Open Library + Tavily discovery in parallel.

    Returns ``{"recommendations": [...], "mode": "live_research",
    "research_status": ..., "message": ...}``. The caller decides whether
    an empty result falls through to legacy modes.
    """
    started = time.monotonic()
    hard_deadline = started + max(1.0, float(settings.live_research_hard_deadline_seconds))
    soft_deadline = started + max(1.0, float(settings.live_research_soft_deadline_seconds))

    def _remaining() -> float:
        return max(0.0, hard_deadline - time.monotonic())

    query_exclusions = extract_query_exclusions(query)
    preferred_genres, reading_preferences, _books = get_recommendation_context(db, user_id)
    preferences = {
        **reading_preferences,
        "content_to_avoid": merge_content_to_avoid(
            reading_preferences.get("content_to_avoid"), query_exclusions
        ),
    }

    # Catalog leg on the calling thread (SQLAlchemy sessions are not
    # shared across threads); network legs run in parallel below.
    catalog_items: list[dict] = []
    try:
        catalog_items = get_recommendations(
            db,
            user_id,
            max(limit * 2, limit),
            extra_content_to_avoid=query_exclusions,
            query_soft_preferences=query_soft_preferences,
        )
    except Exception as exc:
        logger.info(
            "Live research request_id=%s stage=catalog_leg failed error_type=%s",
            get_request_id(),
            type(exc).__name__,
        )

    leg_status: dict[str, str] = {"catalog": "ok" if catalog_items else "empty"}

    def _openlibrary_leg() -> list[ExternalCandidate]:
        timeout = max(1, int(min(10, _remaining() or 1)))
        genres = [g for g in (preferred_genres or []) if isinstance(g, str)][:2]
        queries = [query]
        if genres:
            queries.append(" ".join(genres) + " novel")
        return search_openlibrary_many(queries, limit=max(limit * 2, limit), timeout=timeout)

    def _tavily_leg() -> list[ExternalCandidate]:
        if not (settings.tavily_enabled and settings.tavily_api_key):
            leg_status["tavily"] = "disabled"
            return []
        from backend.services.agentic_discovery_service import (
            _build_tavily_candidate,
            _build_tavily_queries,
        )
        from backend.services.web_discovery_service import (
            _TavilyBudget,
            _get_tavily_ledger,
            _tavily_extract,
            _tavily_search,
        )

        budget = _TavilyBudget(settings, ledger=_get_tavily_ledger())
        planned = _build_tavily_queries(query, None, list(preferred_genres or []), preferences)
        timeout = max(1, int(min(10, _remaining() or 1)))
        results = _tavily_search(planned[:3], budget, timeout=timeout, search_depth="basic")
        if not results:
            leg_status["tavily"] = "empty_or_quota"
            return []
        results.sort(key=lambda r: float(r.get("score") or 0.0), reverse=True)
        top_urls = [r["url"] for r in results[:5]]
        extracted = _tavily_extract(top_urls, budget, timeout=timeout)
        candidates: list[ExternalCandidate] = []
        for result in results:
            candidate = _build_tavily_candidate(
                result, extracted.get(result["url"]), list(preferred_genres or []), preferences
            )
            if candidate is not None:
                candidates.append(candidate)
        leg_status["tavily"] = "ok" if candidates else "empty_or_quota"
        return candidates

    workers = max(1, settings.live_research_max_concurrency)
    external_candidates: list[ExternalCandidate] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_openlibrary_leg): "openlibrary",
            pool.submit(_tavily_leg): "tavily",
        }
        for fut in as_completed(futures):
            leg = futures[fut]
            if time.monotonic() >= hard_deadline and not fut.done():
                leg_status[leg] = "timeout"
                continue
            try:
                external_candidates.extend(fut.result())
            except Exception as exc:  # failure isolation per leg
                leg_status[leg] = "failed"
                logger.info(
                    "Live research request_id=%s stage=%s_leg failed error_type=%s",
                    get_request_id(),
                    leg,
                    type(exc).__name__,
                )

    # Dedupe externals across sources, then drop any that duplicate a
    # catalog work (same normalized title+author).
    from backend.services.web_discovery_service import _dedupe

    external_candidates = _dedupe(external_candidates)
    def _book_field(item: dict, name: str):
        book = item.get("book")
        if isinstance(book, dict):
            return book.get(name)
        return getattr(book, name, None)

    catalog_keys = {
        (_norm(str(_book_field(item, "title") or "")), _norm(str(_book_field(item, "author") or "")))
        for item in catalog_items
        if item.get("book") is not None
    }
    external_items: list[dict] = []
    for candidate in external_candidates:
        if (_norm(candidate.title), _norm(candidate.author)) in catalog_keys:
            continue
        item = _external_item(candidate, list(preferred_genres or []), preferences)
        if item is not None:
            external_items.append(item)

    combined = dedupe_ranked_items([*catalog_items, *external_items])
    combined.sort(key=lambda item: float(item.get("score") or 0.0), reverse=True)
    combined = combined[:limit]

    # Optional single-call LLM rerank, only inside the soft deadline.
    if (
        settings.live_research_llm_enabled
        and len(combined) > 1
        and time.monotonic() < soft_deadline
    ):
        combined = _llm_rerank(combined)

    if leg_status.get("tavily") in ("timeout", "failed") or _remaining() <= 0:
        research_status = "partial"
    elif leg_status.get("tavily") == "empty_or_quota" and settings.tavily_enabled:
        research_status = "degraded"
    else:
        research_status = "complete"

    logger.info(
        "Live research request_id=%s stage=live_research_summary catalog=%d external=%d returned=%d status=%s elapsed=%.2f",
        get_request_id(),
        len(catalog_items),
        len(external_items),
        len(combined),
        research_status,
        time.monotonic() - started,
    )
    return {
        "recommendations": combined,
        "mode": "live_research",
        "research_status": research_status,
        "message": None,
    }
