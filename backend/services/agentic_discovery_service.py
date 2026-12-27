"""Optional CrewAI workflow for grounded, local novel discovery."""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session, selectinload

from backend.core.config import settings
from backend.core.logging_config import get_logger

logger = get_logger("novelnexus.backend.agentic_discovery")
from backend.schemas.evaluation import (
    CandidateEvaluationEvidence,
    CandidateEvaluationInput,
    CandidateEvaluationOutput,
    CandidateEvaluationSet,
    RecommendationAnalystOutput,
    SuitabilityEvaluation,
)
from backend.services.chroma_book_index import ChromaBookIndex, get_chroma_book_index
from backend.services.external_book_source import (
    ExternalCandidate,
    get_request_id,
    new_request_id,
    search_openlibrary_many,
    set_request_id,
)
from backend.services.query_preferences import (
    extract_query_exclusions,
    merge_content_to_avoid,
)
from backend.services.recommendation_scoring import (
    score_book,
    score_external_candidate,
)
from backend.services.recommendation_service import get_recommendation_context
from backend.services.novel_evaluation import (
    build_evaluation_input,
    build_external_evaluation_input,
    build_suitability_evaluation,
    source_reference_url,
)
from backend.services.semantic_embedding import get_embedding_provider
from backend.services.work_dedupe import dedupe_ranked_items, dedupe_similarities
from backend.services.semantic_recommendation_service import (
    cosine_to_semantic_relevance,
    rank_books,
)

# Indirection so tests can stub external discovery without network access.
external_search = search_openlibrary_many
from backend.services.web_discovery_service import (
    _domain,
    _short,
    web_search_many as _web_search_many,
)

# Indirection so tests can stub hybrid web discovery without network access.
web_discovery_search = _web_search_many

# Cap on transient review snippets merged per external candidate.
_MAX_REVIEW_SNIPPETS = 5
# Maximum candidates passed to Crew 2 (evaluation + recommendation).
# Crew 2 time scales roughly linearly with candidate count; limiting to the
# user-requested limit (plus a small buffer) keeps latency within the 120s
# frontend timeout while preserving ranking quality for returned results.
_MAX_CREW2_CANDIDATES = 8
from database.models.book import Book


# Keep the optional local workflow private by default; CrewAI otherwise emits
# anonymous usage telemetry. Set this before its lazy import below.
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")


class ExtractedPreferences(BaseModel):
    """Structured terms returned by the preference-analysis task."""

    model_config = ConfigDict(extra="forbid")

    genres: list[str] = Field(default_factory=list, max_length=20)
    preferred_themes: list[str] = Field(default_factory=list, max_length=20)
    preferred_tones: list[str] = Field(default_factory=list, max_length=10)
    pacing: list[str] = Field(default_factory=list, max_length=5)
    desired_length: list[str] = Field(default_factory=list, max_length=5)
    content_to_avoid: list[str] = Field(default_factory=list, max_length=20)


class CandidateSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    book_ids: list[int] = Field(default_factory=list, max_length=50)


# --- Structured-output failure diagnostics (read-only, secret-redacting) ---
_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9]{8,}"),
    re.compile(r"gsk_[A-Za-z0-9]{8,}"),
    re.compile(r"AIza[A-Za-z0-9_\-]{8,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]{8,}", re.IGNORECASE),
    re.compile(r"(x-api-key\s*[:=]\s*)\S+", re.IGNORECASE),
)
_RAW_OUTPUT_LIMIT = 800


def _redact(text: str) -> str:
    """Redact credential-like substrings; never returns raw secrets."""
    cleaned = text
    for pattern in _SECRET_PATTERNS:
        cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned


def _safe_raw_output(task_output: object) -> str | None:
    """Return a redacted, truncated raw output string if CrewAI exposes one."""
    for attr in ("raw", "text", "output"):
        value = getattr(task_output, attr, None)
        if isinstance(value, str) and value.strip():
            return _redact(value[:_RAW_OUTPUT_LIMIT])
    return None


def _log_structured_failure(
    task_output: object, task_name: str, schema_cls: type[BaseModel]
) -> None:
    """Log task/schema, validation errors, and redacted raw output (if any)."""
    raw = _safe_raw_output(task_output)
    errors: Any = None
    if raw is not None:
        try:
            schema_cls.model_validate_json(raw)
        except Exception as exc:  # capture pydantic errors without raising
            errors = getattr(exc, "errors", lambda: None)()
    logger.error(
        "Structured output validation failed task=%s schema=%s errors=%s raw=%s",
        task_name,
        schema_cls.__name__,
        errors,
        raw,
    )


def _normalize_phrase(value: str) -> str:
    return " ".join(re.findall(r"[\w]+", value.casefold(), flags=re.UNICODE))


def keep_explicit_query_preferences(
    query: str, preferences: ExtractedPreferences
) -> ExtractedPreferences:
    """Reject extracted terms not literally present in the reader's request.

    This conservative check prevents the LLM from silently adding a genre or
    content preference that the user did not express. It can omit synonyms.
    """
    query_text = f" {_normalize_phrase(query)} "
    accepted: dict[str, list[str]] = {}
    for field_name in ExtractedPreferences.model_fields:
        values = getattr(preferences, field_name)
        accepted[field_name] = []
        seen: set[str] = set()
        for value in values:
            phrase = _normalize_phrase(value)
            if phrase and f" {phrase} " in query_text and phrase not in seen:
                accepted[field_name].append(value.strip())
                seen.add(phrase)
    # B4: normalize avoid values so an LLM-returned "exclude cultivation"
    # becomes the bare searchable term "cultivation" instead of passing
    # through as an ineffective literal phrase.
    accepted["content_to_avoid"] = merge_content_to_avoid(
        accepted.get("content_to_avoid", [])
    )
    return ExtractedPreferences(**accepted)


def merge_preferences(
    saved_genres: list[str],
    saved_preferences: dict[str, Any],
    extracted: ExtractedPreferences,
) -> tuple[list[str], dict[str, Any]]:
    genres = list(saved_genres)
    preferences = dict(saved_preferences)
    for field_name in ExtractedPreferences.model_fields:
        current = preferences.get(field_name, [])
        if isinstance(current, str):
            values = [current]
        elif isinstance(current, (list, tuple)):
            values = list(current)
        else:
            values = []
        values.extend(getattr(extracted, field_name))
        unique = []
        seen = set()
        for value in values:
            if isinstance(value, str) and value.strip():
                key = _normalize_phrase(value)
                if key not in seen:
                    unique.append(value.strip())
                    seen.add(key)
        preferences[field_name] = unique
    extracted_genres = preferences.pop("genres", [])
    for genre in extracted_genres:
        if _normalize_phrase(genre) not in {_normalize_phrase(item) for item in genres}:
            genres.append(genre)
    return genres, preferences


def _make_crew_tool(
    index: ChromaBookIndex,
    original_query: str,
    eligible_ids: list[int],
    pool_size: int,
    eligible_books: list[Book],
):
    """Create a request-scoped CrewAI tool and retrieval-result collector."""
    from crewai.tools import BaseTool
    from pydantic import PrivateAttr

    class SearchArguments(BaseModel):
        query: str = Field(description="The reader's original discovery request")

    class ChromaSearchTool(BaseTool):
        name: str = "search_novel_catalog"
        description: str = (
            "Search the persistent NovelNexus catalog vector index. Use this tool "
            "to retrieve candidate book IDs and similarity values; it returns only "
            "catalog records, never chapter content."
        )
        args_schema: type[BaseModel] = SearchArguments
        _index: ChromaBookIndex = PrivateAttr()
        _query: str = PrivateAttr()
        _eligible_ids: list[int] = PrivateAttr()
        _books_by_id: dict[int, Book] = PrivateAttr()
        _pool_size: int = PrivateAttr()
        _retrieved: dict[int, float] = PrivateAttr(default_factory=dict)

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self._index = index
            self._query = original_query
            self._eligible_ids = eligible_ids
            self._pool_size = pool_size
            self._books_by_id = {book.id: book for book in eligible_books}

        def _run(self, query: str) -> str:
            # Use the exact reader request; the model cannot rewrite the query
            # to broaden the search or inject another user's information.
            self._retrieved = self._index.search(
                self._query, self._eligible_ids, self._pool_size
            )
            return json.dumps(
                [
                    {
                        **build_evaluation_input(
                            self._books_by_id[book_id]
                        ).model_dump(mode="json"),
                        "cosine_similarity": similarity,
                    }
                    for book_id, similarity in self._retrieved.items()
                    if book_id in self._books_by_id
                ]
            )

    return ChromaSearchTool(), lambda tool: dict(tool._retrieved)


_QUERY_STOPWORDS = {
    "a", "an", "the", "and", "or", "with", "about", "for", "of", "to", "in",
    "on", "that", "this", "book", "books", "novel", "novels", "story", "stories",
    "read", "reading", "want", "like", "looking", "something", "please", "find",
    "me", "my", "i", "is", "are", "be", "some", "any", "new", "good", "great",
}

_GENERIC_SINGLE_WORDS = {
    "fantasy", "fiction", "novel", "story", "adventure", "romance", "mystery",
}


def _query_terms(values, limit):
    terms = []
    seen = set()
    for value in values or []:
        if not isinstance(value, str):
            continue
        cleaned = " ".join(value.split())
        key = cleaned.casefold()
        if cleaned and key not in seen:
            seen.add(key)
            terms.append(cleaned)
        if len(terms) >= limit:
            break
    return terms


# Nonfiction markers are split into two tiers so the relevance gate can tell
# confirmed nonfiction apart from words that also occur in fiction titles.
#
# Decisive markers are unambiguous academic/reference signals. When present in
# the title or structured metadata they reject the candidate even if a preferred
# genre also matches, because the record is clearly nonfiction.
_DECISIVE_NONFICTION_MARKERS = {
    "conference", "conferences", "proceedings", "journal", "journals",
    "academic", "research", "thesis", "dissertation", "nonfiction", "textbook",
    "symposium", "workshop", "bibliography", "encyclopedia", "geopolitics",
    "geopolitical", "geography", "geographic", "dictionary", "atlas",
    "demographics", "demographic", "economics", "economic", "compilation",
    "manual",
}

# Ambiguous markers can legitimately appear in fantasy titles ("A Map of Magic",
# "Nation of Souls", "The Paper Kingdom"). They never reject a candidate on
# their own; they only contribute to a "no positive evidence" rejection when no
# preferred-genre evidence exists.
_AMBIGUOUS_NONFICTION_MARKERS = {
    "paper", "papers", "study", "studies", "report", "reports", "political",
    "politics", "travel", "tour", "reference", "map", "maps", "nation",
    "nations", "document",
}

# Backwards-friendly union of every marker (used for documentation/telemetry).
_NONFICTION_MARKERS = _DECISIVE_NONFICTION_MARKERS | _AMBIGUOUS_NONFICTION_MARKERS

# External candidates need at least this hybrid score to reach Crew 2. Local
# candidates already require semantic >= 0.65 (hybrid >= ~45 from semantics
# alone); a low bar of 1.0 admits candidates with any real signal while
# rejecting near-noise.
EXTERNAL_MIN_HYBRID = 1.0

# Per-field cap for diagnostic log text so a single candidate cannot flood logs.
_LOG_TEXT_LIMIT = 120


def _token_set(text: str) -> set[str]:
    return set(re.findall(r"[\w]+", (text or "").casefold(), flags=re.UNICODE))


def _log_text(value: object, limit: int = _LOG_TEXT_LIMIT) -> str | None:
    """Return a trimmed, single-line string that is safe to log per candidate."""
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())
    if not cleaned:
        return None
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "…"


def _external_relevance_decision(
    candidate: ExternalCandidate, preferred_genres, reading_preferences
) -> tuple[bool, str, dict]:
    """Decide relevance and return ``(accepted, reason, evidence)``.

    ``reason`` is one of ``accepted``, ``rejected_nonfiction`` or
    ``no_positive_evidence``. The evidence dict is intentionally small and
    secret-free so it can be emitted as one structured log entry per candidate.
    """
    title = candidate.title or ""
    description = candidate.description or ""
    structured_values = [*candidate.genres, *candidate.tags]
    structured = " ".join(structured_values)

    # Markers are matched against the title and structured metadata only, never
    # the description, so a fantasy blurb mentioning students/tests is not
    # rejected. Ambiguous words are tracked separately from decisive ones.
    marker_tokens = _token_set(f"{title} {structured}")
    decisive_hits = sorted(marker_tokens & _DECISIVE_NONFICTION_MARKERS)
    ambiguous_hits = sorted(marker_tokens & _AMBIGUOUS_NONFICTION_MARKERS)

    wanted: list[str] = []
    for value in list(preferred_genres or []) + list(
        (reading_preferences or {}).get("preferred_themes", [])
    ) + list((reading_preferences or {}).get("preferred_tones", [])):
        if isinstance(value, str) and value.strip():
            wanted.append(value.strip())

    wanted_norm = {_normalize_phrase(value) for value in wanted if value.strip()}
    structured_norm = {
        _normalize_phrase(value) for value in structured_values if value.strip()
    }
    structured_genre_match = bool(structured_norm & wanted_norm)

    # Title/description text matches require a specific phrase: either a
    # multi-word preference or a preferred genre. A single generic noun such as
    # "world" is not sufficient evidence.
    genres_norm = {
        _normalize_phrase(value)
        for value in (preferred_genres or [])
        if isinstance(value, str) and value.strip()
    }
    text_norm = f" {_normalize_phrase(f'{title} {description}')} "
    multiword_match = False
    for phrase in wanted_norm:
        if not phrase:
            continue
        if len(phrase.split()) >= 2 or phrase in genres_norm:
            if f" {phrase} " in text_norm:
                multiword_match = True
                break

    positive_evidence = structured_genre_match or multiword_match

    subjects: list[str] = []
    for item in structured_values[:5]:
        text = _log_text(item, 60)
        if text:
            subjects.append(text)

    evidence = {
        "candidate_id": candidate.candidate_id,
        "external_id": candidate.external_id,
        "title": _log_text(title),
        "author": _log_text(candidate.author),
        "subjects": subjects,
        "has_description": bool(description.strip()),
        "preferred_genre_match": structured_genre_match,
        "multiword_preference_match": multiword_match,
        "decisive_markers": decisive_hits,
        "ambiguous_markers": ambiguous_hits,
    }

    # Confirmed nonfiction: a decisive marker outranks any genre match.
    if decisive_hits:
        return False, "rejected_nonfiction", evidence
    # Ambiguous words never reject on their own; explicit genre evidence wins.
    if positive_evidence:
        return True, "accepted", evidence
    # No decisive marker and no positive evidence: insufficient, not confirmed.
    return False, "no_positive_evidence", evidence


def is_relevant_external(
    candidate: ExternalCandidate, preferred_genres, reading_preferences
) -> bool:
    """Conservative relevance gate using only supplied metadata.

    Rejects confirmed nonfiction and requires positive preference evidence
    (structured genre/tag match or an explicit multi-word/genre title match).
    Ambiguous words that also occur in fiction titles (map, nation, paper) do not
    reject a candidate that carries explicit preferred-genre evidence. Missing
    descriptions alone never make a candidate relevant.
    """
    accepted, _reason, _evidence = _external_relevance_decision(
        candidate, preferred_genres, reading_preferences
    )
    return accepted


def build_external_queries(
    query: str, preferences: ExtractedPreferences, max_queries: int = 3
) -> list[str]:
    """Derive up to three concise, fiction-oriented catalog queries.

    The full natural-language prompt is never sent to the external catalog. At
    least two meaningful terms are required so a bare generic genre (which tends
    to retrieve academic/nonfiction records) is not sent.
    """
    genres = _query_terms(preferences.genres, 2)
    themes = _query_terms(preferences.preferred_themes, 2)
    tones = _query_terms(preferences.preferred_tones, 1)
    pacing = _query_terms(preferences.pacing, 1)
    length = _query_terms(preferences.desired_length, 1)

    candidates: list[str] = []
    if genres and (themes or tones):
        candidates.append(" ".join(genres[:1] + (themes[:1] or tones[:1])))
    if genres and (pacing or tones):
        candidates.append(" ".join(genres[:1] + (pacing[:1] or tones[:1])))
    if themes and (tones or length):
        candidates.append(" ".join(themes[:1] + (tones[:1] or length[:1])))

    if not candidates:
        words = [
            word
            for word in re.findall(r"[\w]+", query or "")
            if word.casefold() not in _QUERY_STOPWORDS
        ][:5]
        if len(words) >= 2:
            candidates.append(" ".join(words[:4]))

    result: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        cleaned = " ".join(candidate.split())[:60].strip()
        if len(cleaned.split()) < 2:
            continue
        key = cleaned.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(cleaned)
        if len(result) >= max_queries:
            break
    return result


# ---------------------------------------------------------------------------
# Tavily deep research helpers
# ---------------------------------------------------------------------------

_TAVILY_DOMAINS = [
    "royalroad.com",
    "novelupdates.com",
    "novelfire.com",
    "scribblehub.com",
    "wattpad.com",
]


def _build_tavily_queries(
    query: str,
    extracted: object,
    genres: list[str],
    preferences: dict,
) -> list[str]:
    """Generate focused, domain-specific Tavily queries from user preferences.

    Returns up to 6 queries covering multiple novel platforms and the reader's
    explicit preferences. Repeated identical queries are avoided.
    """
    query_terms = []
    for value in (genres or [])[:3]:
        if isinstance(value, str) and value.strip():
            query_terms.append(value.strip())

    queries: list[str] = []
    seen: set[str] = set()

    def _add(q: str) -> None:
        key = q.strip().casefold()
        if key and key not in seen:
            seen.add(key)
            queries.append(q.strip())

    # Domain-specific platform searches for ALL supported domains.
    # Excluded terms are never added as positive search terms (Phase L1):
    # content_to_avoid is enforced in post-retrieval hard filtering, where
    # it cannot pollute (or invert) search ranking.
    for domain in _TAVILY_DOMAINS:
        if query_terms:
            _add(f"site:{domain} {' '.join(query_terms[:2])} novel")
        else:
            _add(f"site:{domain} fantasy novel")
    if len(queries) >= 6:
        return queries[:6]

    # Preference-driven search (positive terms only)
    if query_terms:
        _add(" ".join(query_terms[:2]) + " novel")
    if len(queries) >= 6:
        return queries[:6]

    # Fallback from raw query
    raw_words = [w for w in re.findall(r"[\w]+", query or "") if w.casefold() not in _QUERY_STOPWORDS][:4]
    if len(raw_words) >= 2:
        _add(" ".join(raw_words))

    # Generic novel discovery fillers
    if not queries:
        _add("progression fantasy novel royalroad")
        _add("litrpg novel scribblehub")

    return queries[:6]


def _build_tavily_candidate(
    search_result: dict,
    extracted_page: dict | None,
    preferred_genres: list[str],
    preferences: dict,
) -> ExternalCandidate | None:
    """Build an ExternalCandidate from a Tavily search result + optional extract.

    Parses title, author, premise, protagonist, genres, publication info from
    search snippets and extracted page content. Never invents missing fields.
    """
    url = search_result.get("url", "")
    title = search_result.get("title", "") or ""
    snippet = search_result.get("content", "") or ""
    score = search_result.get("score", 0.0)

    if not title or not url:
        return None

    # Start from search-result metadata
    premise = None
    protagonist = None
    publication_info = None
    # Provenance: user preferred genres are NOT candidate evidence and must
    # never be copied onto the candidate. Genre relevance is scored later
    # only when supported by candidate text/metadata itself.
    extracted_genres: list[str] = []
    evidence_urls = [url]
    confidence_level = "low"
    verification_status = "unverified"

    # Use extracted page content for deeper parsing
    if extracted_page:
        raw_content = extracted_page.get("raw_content", "") or ""
        page_title = extracted_page.get("title") or title
        if page_title:
            title = page_title
        # Parse author from content (heuristic)
        author_match = re.search(
            r"(?:by|author)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
            raw_content,
            re.IGNORECASE,
        )
        author = author_match.group(1).strip() if author_match else None
        # Parse premise (first substantive paragraph)
        paragraphs = [p.strip() for p in raw_content.split("\n") if len(p.strip()) > 50]
        premise = paragraphs[0][:500] if paragraphs else snippet[:500]
        # Detect publication status (heuristic signal only; see confidence
        # rules below -- regex-derived fields never raise confidence alone)
        if re.search(r"(?:completed|finished|complete)", raw_content, re.IGNORECASE):
            publication_info = "completed"
        elif re.search(r"(?:ongoing|hiatus|hiatus|hiatus)", raw_content, re.IGNORECASE):
            publication_info = "ongoing"
        # Evidence confidence (Phase L1): an extract alone does NOT make a
        # candidate partially_verified. All page fields above are regex
        # heuristics and stay low-confidence unless two independent fields
        # from the page agree with the search result: the page title must
        # match the search-result title (normalized), an author must have
        # been extracted, and the premise must be substantive (>=80 chars).
        def _norm_title(value: str) -> str:
            return " ".join(re.sub(r"[^a-z0-9 ]", " ", (value or "").casefold()).split())

        title_agrees = _norm_title(page_title) == _norm_title(search_result.get("title", ""))
        if title_agrees and author and premise and len(premise) >= 80:
            confidence_level = "medium"
            verification_status = "partially_verified"
        evidence_urls.append(url)
    else:
        author = None
        premise = snippet[:500] if snippet else None
        confidence_level = "low"
        verification_status = "unverified"

    # Detect protagonist (heuristic: named character in premise)
    protagonist = None
    if premise:
        proto_match = re.search(
            r"(?:protagonist|main character|hero|heroine)\s+(?:is\s+)?([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
            premise,
            re.IGNORECASE,
        )
        if proto_match:
            protagonist = proto_match.group(1).strip()

    # Detect ability/power mechanics from premise
    # (kept as tags for evaluation agent to interpret)
    tags: list[str] = []
    if premise:
        lowered = premise.casefold()
        if "steal" in lowered or "theft" in lowered:
            tags.append("ability_theft")
        if "absorb" in lowered:
            tags.append("ability_absorption")
        if "copy" in lowered:
            tags.append("ability_copying")
        if "level" in lowered or "system" in lowered:
            tags.append("progression")

    return ExternalCandidate(
        candidate_id=f"tavily:{_short(url)}:{_short(title)}",
        title=title.strip(),
        author=author,
        description=premise,
        cover_url=None,
        source="tavily",
        external_id=_short(url),
        source_url=url,
        genres=extracted_genres,
        tags=tags,
        metadata_available=bool(premise or author),
        source_domain=_domain(url),
        discovery_provider="tavily",
        metadata_provenance="tavily_search_extract",
        source_urls=[url],
        review_snippets=[],
        extracted_content=extracted_page.get("raw_content") if extracted_page else None,
        premise=premise,
        protagonist=protagonist,
        publication_info=publication_info,
        evidence_urls=evidence_urls,
        confidence_level=confidence_level,
        verification_status=verification_status,
    )


def _make_external_tool(original_query: str, limit: int):
    """Create a request-scoped external catalog search tool (Open Library)."""
    from crewai.tools import BaseTool

    class ExternalSearchArguments(BaseModel):
        query: str = Field(description="The reader's discovery request")

    class ExternalCatalogSearchTool(BaseTool):
        name: str = "search_external_catalog"
        description: str = (
            "Search the external Open Library catalog for books that may not exist "
            "in the local NovelNexus database. Returns candidate titles, authors, "
            "descriptions, cover URLs, and source links. Never returns chapter text."
        )
        args_schema: type[BaseModel] = ExternalSearchArguments

        def _run(self, query: str) -> str:
            queries = build_external_queries(original_query, ExtractedPreferences())
            candidates = search_openlibrary_many(queries, limit)
            return json.dumps(
                [
                    {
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
                    }
                    for candidate in candidates
                ]
            )

    return ExternalCatalogSearchTool()


# ---------------------------------------------------------------------------
# Tavily Search + Extract tools for the Discovery Researcher
# ---------------------------------------------------------------------------

_TAVILY_SEARCH_DESCRIPTION = (
    "Search the live web for novel candidates. Returns URLs, titles, snippets "
    "and relevance scores. Use search_depth='basic' for broad discovery and "
    "'advanced' for deeper research. Pass domain-specific queries (e.g. "
    "\"royalroad.com litrpg progression fantasy\") to target specific platforms."
    " Requires both 'query' and 'search_depth'."
)


def _make_tavily_search_tool(budget) -> object:
    """Create a request-scoped Tavily Search CrewAI tool.

    The tool calls the Tavily search API and returns structured results
    (title, URL, snippet, score). Budget is shared with the extract tool.
    """
    from crewai.tools import BaseTool
    from pydantic import BaseModel, Field

    class TavilySearchArguments(BaseModel):
        query: str = Field(description="Natural-language web search query")
        search_depth: str = Field(
            default="basic",
            description="Search depth: 'basic' for broad discovery, "
            "'advanced' for deeper research.",
        )

    class TavilySearchTool(BaseTool):
        name: str = "tavily_search"
        description: str = _TAVILY_SEARCH_DESCRIPTION
        args_schema: type[BaseModel] = TavilySearchArguments
        _budget: object = None

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self._budget = budget

        def _run(self, query: str, search_depth: str = "basic") -> str:
            from backend.services.web_discovery_service import (
                _tavily_search,
            )

            results = _tavily_search(
                [query],
                self._budget,
                timeout=settings.web_discovery_timeout_seconds,
                search_depth=search_depth,
            )
            import json as _json

            return _json.dumps(results, ensure_ascii=False)

    return TavilySearchTool()


_TAVILY_EXTRACT_DESCRIPTION = (
    "Extract full content from one or more web page URLs using Tavily Extract. "
    "Returns the extracted title and raw_content for each URL. Use this after "
    "tavily_search to read original novel pages. Requires 'urls' (list of strings)."
)


def _make_tavily_extract_tool(budget) -> object:
    """Create a request-scoped Tavily Extract CrewAI tool.

    The tool calls the Tavily extract API and returns extracted page content
    (title, raw_content). Budget is shared with the search tool.
    """
    from crewai.tools import BaseTool
    from pydantic import BaseModel, Field

    class TavilyExtractArguments(BaseModel):
        urls: list[str] = Field(
            description="List of web page URLs to extract content from"
        )

    class TavilyExtractTool(BaseTool):
        name: str = "tavily_extract"
        description: str = _TAVILY_EXTRACT_DESCRIPTION
        args_schema: type[BaseModel] = TavilyExtractArguments
        _budget: object = None

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self._budget = budget

        def _run(self, urls: list[str]) -> str:
            from backend.services.web_discovery_service import (
                _tavily_extract,
            )

            results = _tavily_extract(
                urls,
                self._budget,
                timeout=settings.web_discovery_timeout_seconds,
            )
            import json as _json

            return _json.dumps(results, ensure_ascii=False)

    return TavilyExtractTool()


def run_discovery_crew(
    query: str,
    eligible_books: list[Book],
    *,
    index: ChromaBookIndex,
    retrieved_ids: list[int],
):
    """Run preference and Chroma-retrieval tasks through one sequential crew."""
    from crewai import Agent, Crew, Process, Task

    from backend.services.llm_provider import create_llm

    llm = create_llm()
    preference_agent = Agent(
        role="Novel Preference Analyst",
        goal="Extract only preferences explicitly stated in the reader's request.",
        backstory=(
            "You are a careful analyst. Never infer unstated genres, themes, or "
            "avoidances. Copy concise phrases from the request into the matching fields."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=3,
    )
    search_tool, collected_search = _make_crew_tool(
        index,
        query,
        retrieved_ids,
        max(settings.ai_candidate_pool_size, 1),
        eligible_books,
    )
    # Per-request Tavily budget shared by search + extract tools.
    from backend.services.web_discovery_service import _TavilyBudget, _get_tavily_ledger

    tavily_budget = _TavilyBudget(settings, ledger=_get_tavily_ledger())
    tavily_search_tool = _make_tavily_search_tool(tavily_budget)
    tavily_extract_tool = _make_tavily_extract_tool(tavily_budget)
    discovery_agent = Agent(
        role="Novel Discovery Researcher",
        goal=(
            "Discover novel candidates across accessible websites using Tavily "
            "Search and Extract, then read original pages to verify title, author, "
            "premise, protagonist, genres, themes, and publication status."
        ),
        backstory=(
            "You are a deep-research agent for novel discovery. Always call "
            "tavily_search first with focused, domain-specific queries (Royal Road, "
            "Novel Updates, NovelFire, Scribble Hub, Wattpad, and other indexed novel "
            "platforms). Then call tavily_extract on promising original novel pages "
            "to read their full content. Never create book IDs or book facts. "
            "Extract only what is actually on the page; mark inaccessible pages "
            "honestly. Deduplicate candidates by normalized title and author."
        ),
        llm=llm,
        tools=[
            search_tool,
            _make_external_tool(query, 5),
            tavily_search_tool,
            tavily_extract_tool,
        ],
        verbose=False,
        allow_delegation=False,
        max_iter=3,
    )
    preference_task = Task(
        description=(
            "Analyze this reader request: {query}\nExtract only literal, explicit "
            "preference phrases into the requested structured fields. Return empty "
            "lists when not explicit."
        ),
        expected_output="Validated structured preferences with no inferred values.",
        agent=preference_agent,
        output_pydantic=ExtractedPreferences,
    )
    discovery_task = Task(
        description=(
            "For the reader request {query}, call search_novel_catalog exactly once. "
            "Return only IDs from its search results, in relevance order."
        ),
        expected_output="A list of retrieved catalog book IDs only.",
        agent=discovery_agent,
        context=[preference_task],
        output_pydantic=CandidateSelection,
    )
    crew = Crew(
        agents=[preference_agent, discovery_agent],
        tasks=[preference_task, discovery_task],
        process=Process.sequential,
        verbose=False,
    )
    result = crew.kickoff(inputs={"query": query})
    task_outputs = getattr(result, "tasks_output", None) or []
    if len(task_outputs) < 2:
        raise RuntimeError("CrewAI returned incomplete task output")
    preferences = getattr(task_outputs[0], "pydantic", None)
    selection = getattr(task_outputs[1], "pydantic", None)
    if not isinstance(preferences, ExtractedPreferences):
        _log_structured_failure(task_outputs[0], "preference_task", ExtractedPreferences)
        raise ValueError("CrewAI preference output did not validate")
    if not isinstance(selection, CandidateSelection):
        _log_structured_failure(task_outputs[1], "discovery_task", CandidateSelection)
        raise ValueError("CrewAI candidate output did not validate")
    return (
        keep_explicit_query_preferences(query, preferences),
        selection.book_ids,
        collected_search(search_tool),
    )


def run_evaluation_and_recommendation_crew(
    query: str,
    preferences: dict[str, Any],
    candidates: list[CandidateEvaluationInput],
    ranked: list[dict],
) -> tuple[dict[int, CandidateEvaluationOutput], dict[int, str], list[int]]:
    """Evaluate every source-backed candidate, then compare and rank them."""
    from crewai import Agent, Crew, Process, Task

    from backend.services.llm_provider import create_llm

    llm = create_llm()
    evaluation_agent = Agent(
        role="Novel Evaluation Analyst",
        goal="Assess every candidate using only supplied catalog and source evidence.",
        backstory=(
            "You evaluate each supplied book independently against reader preferences. "
            "Separate synopsis and structured metadata assessment from source ratings "
            "and actual review evidence. Never invent reviews, ratings, or book facts. "
            "Only report recurring review strengths or criticisms when at least two "
            "provided review IDs support them. Mark evidence gaps explicitly."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=3,
    )
    recommendation_agent = Agent(
        role="Recommendation Analyst",
        goal="Rank evaluated books by this reader's suitability, not popularity.",
        backstory=(
            "Compare the supplied evaluations and backend hybrid scores. Prefer "
            "personal suitability evidence over popularity. Treat source ratings as "
            "popularity/context only, never as a substitute for preference fit. "
            "Explain strong and weak matches using supplied evidence only."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
        max_iter=3,
    )
    def _item_id(item):
        if "book" in item:
            return item["book"].id
        return item["external_book"]["candidate_id"]

    score_by_id = {_item_id(item): item["score"] for item in ranked}
    candidate_payload = [
        {
            **candidate.model_dump(mode="json"),
            "hybrid_score": score_by_id.get(candidate.book_id, 0),
        }
        for candidate in candidates
    ]
    evaluation_task = Task(
        description=(
            "Evaluate every candidate for this request: {query}. Reader preferences: "
            "{preferences}. Assess description and structured metadata separately. "
            "Use rating evidence only from source_evidence.ratings and cite its list "
            "index. Analyze sentiment and recurring review strengths/criticisms only "
            "from source_evidence.reviews and cite their exact review_id values. "
            "A review finding is recurring only if at least two distinct supplied "
            "reviews support it. If ratings or reviews are empty, do not infer them. "
            "Return one assessment for every candidate ID. Candidates: {candidates}"
        ),
        expected_output=(
            "Validated suitability assessments with separate description, metadata, "
            "rating, and review evidence; mark unavailable evidence honestly."
        ),
        agent=evaluation_agent,
        output_pydantic=CandidateEvaluationSet,
    )
    required_ids = [candidate.book_id for candidate in candidates]
    recommendation_task = Task(
        description=(
            "Compare the candidate evaluations and backend hybrid scores for {query}. "
            "Return every supplied candidate exactly once, ordered by personalized "
            "suitability. You MUST return exactly these book_id values, each exactly "
            f"once, with no additions, omissions, or duplicates: {required_ids}. "
            f"Required count: {len(required_ids)}. Use the exact ID values exactly as "
            "supplied (integers stay integers; strings such as openlibrary:... stay "
            "strings). "
            "A high rating count or average is popularity context, not "
            "proof of fit. Explain strong and weak matches using only the candidate "
            "records and evaluation evidence. Candidate records and scores: {candidates}"
        ),
        expected_output=(
            "Every candidate ID ranked by personal suitability with a concise, "
            "evidence-grounded rationale."
        ),
        agent=recommendation_agent,
        context=[evaluation_task],
        output_pydantic=RecommendationAnalystOutput,
    )
    crew = Crew(
        agents=[evaluation_agent, recommendation_agent],
        tasks=[evaluation_task, recommendation_task],
        process=Process.sequential,
        verbose=False,
    )
    result = crew.kickoff(
        inputs={
            "query": query,
            "preferences": json.dumps(preferences),
            "candidates": json.dumps(candidate_payload, default=str),
        }
    )
    task_outputs = getattr(result, "tasks_output", None) or []
    if len(task_outputs) < 2:
        raise RuntimeError("CrewAI evaluation workflow returned incomplete task output")
    evaluations = getattr(task_outputs[0], "pydantic", None)
    recommendations = getattr(task_outputs[1], "pydantic", None)
    if not isinstance(evaluations, CandidateEvaluationSet):
        raise ValueError("CrewAI evaluation output did not validate")
    if not isinstance(recommendations, RecommendationAnalystOutput):
        raise ValueError("CrewAI recommendation output did not validate")

    candidate_ids = {_canonical_id(candidate.book_id) for candidate in candidates}
    evaluation_ids = [
        _canonical_id(item.book_id) for item in evaluations.evaluations
    ]
    ranked_ids = [
        _canonical_id(item.book_id) for item in recommendations.ranked_candidates
    ]
    logger.info(
        "Recommendation IDs request_id=%s stage=analyst_ids expected=%s returned=%s",
        get_request_id(),
        sorted(str(item) for item in candidate_ids),
        sorted(str(item) for item in ranked_ids),
    )
    if (
        set(evaluation_ids) != candidate_ids
        or len(evaluation_ids) != len(candidate_ids)
    ):
        logger.warning(
            "Evaluation candidate ID mismatch %s",
            _id_report(candidate_ids, evaluation_ids),
        )
        raise ValueError("Evaluation agent did not assess each candidate exactly once")
    if set(ranked_ids) != candidate_ids or len(ranked_ids) != len(candidate_ids):
        logger.warning(
            "Recommendation candidate ID mismatch %s",
            _id_report(candidate_ids, ranked_ids),
        )
        raise ValueError("Recommendation analyst did not rank each candidate exactly once")

    return (
        {
            _canonical_id(item.book_id): item
            for item in evaluations.evaluations
        },
        {
            _canonical_id(item.book_id): item.rationale.strip()
            for item in recommendations.ranked_candidates
        },
        ranked_ids,
    )


def _default_evidence_provider():
    """Return the Royal Road evidence adapter when enabled and configured.

    Uses the evidence service's own ``is_configured()`` check so API-key and
    placeholder validation live in one place. Returns None when the feature is
    disabled or unconfigured, so the caller falls back to empty evidence without
    any network request.
    """
    from backend.services.royalroad_evidence_service import (
        fetch_candidate_evidence,
        is_configured,
    )

    if is_configured():
        return fetch_candidate_evidence
    return None


def _all_catalog_books(db: Session) -> list[Book]:
    return (
        db.query(Book)
        .options(
            selectinload(Book.genres),
            selectinload(Book.themes),
            selectinload(Book.tags),
        )
        .order_by(Book.id)
        .all()
    )


def _canonical_id(value):
    """Canonicalize a candidate ID so int/str formats compare consistently.

    Local MySQL IDs are ints; external IDs are strings like ``openlibrary:OL1W``.
    Models sometimes return local IDs as numeric strings, so ``"1"`` and ``1``
    are treated as the same candidate without weakening exact-once validation.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text.isdigit():
            return int(text)
        return text
    return value


def _id_report(expected, returned):
    expected_set = set(expected)
    returned_set = set(returned)
    duplicates = sorted(
        str(key) for key, count in Counter(returned).items() if count > 1
    )
    return {
        "expected_count": len(expected_set),
        "returned_count": len(returned),
        "expected": sorted(str(item) for item in expected_set),
        "returned": sorted(str(item) for item in returned_set),
        "missing": sorted(str(item) for item in expected_set - returned_set),
        "unexpected": sorted(str(item) for item in returned_set - expected_set),
        "duplicates": duplicates,
    }


def _normalize_title_author(title: str | None, author: str | None) -> tuple[str, str]:
    return (
        " ".join((title or "").casefold().split()),
        " ".join((author or "").casefold().split()),
    )


def _merge_external_duplicates(
    candidates: list[ExternalCandidate],
) -> list[ExternalCandidate]:
    """Merge external candidates that share a normalized title+author.

    Source URLs and transient review snippets are combined; richer metadata
    (description, author, domain, provider) wins over incomplete records.
    """
    merged: dict[tuple[str, str], ExternalCandidate] = {}
    order: list[tuple[str, str]] = []
    for candidate in candidates:
        key = _normalize_title_author(candidate.title, candidate.author)
        existing = merged.get(key)
        if existing is None:
            merged[key] = candidate
            order.append(key)
            continue
        existing.source_urls = list(
            dict.fromkeys([*existing.source_urls, *candidate.source_urls])
        )
        existing.review_snippets = list(
            {
                snippet["review_id"]: snippet
                for snippet in [
                    *existing.review_snippets,
                    *candidate.review_snippets,
                ]
            }.values()
        )[:_MAX_REVIEW_SNIPPETS]
        if not existing.description and candidate.description:
            existing.description = candidate.description
            existing.metadata_available = True
        if not existing.author and candidate.author:
            existing.author = candidate.author
        if not existing.source_domain and candidate.source_domain:
            existing.source_domain = candidate.source_domain
        if not existing.discovery_provider and candidate.discovery_provider:
            existing.discovery_provider = candidate.discovery_provider
        if not existing.metadata_provenance and candidate.metadata_provenance:
            existing.metadata_provenance = candidate.metadata_provenance
    return [merged[key] for key in order]


def _cosine(left: list[float], right: list[float]) -> float:
    if not left or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def _external_document(candidate: ExternalCandidate) -> str:
    parts = [f"Title: {candidate.title}"]
    if candidate.author:
        parts.append(f"Author: {candidate.author}")
    if candidate.description:
        parts.append(f"Description: {candidate.description}")
    if candidate.tags:
        parts.append("Tags: " + ", ".join(candidate.tags))
    return "\n".join(parts)


def _rank_external(
    query: str,
    candidates: list[ExternalCandidate],
    provider,
    limit: int,
    preferred_genres,
    reading_preferences,
) -> list[dict]:
    """Rank external candidates comparably to local ones.

    External items receive the same deterministic profile component as local
    books (via ``score_book``) so the 0.30 deterministic weight is not silently
    forfeited. Below-floor semantic relevance contributes 0 but the deterministic
    component still applies, and items are still passed to Crew 2.
    """
    if not candidates:
        return []
    documents = [_external_document(candidate) for candidate in candidates]
    try:
        vectors = provider.embed(
            [f"query: {query}", *(f"passage: {document}" for document in documents)]
        )
    except Exception as exc:
        logger.warning(
            "External embedding request_id=%s stage=external_embed embedded=0 failed=%d error_type=%s",
            get_request_id(),
            len(candidates),
            type(exc).__name__,
        )
        raise
    if len(vectors) != len(candidates) + 1:
        logger.warning(
            "External embedding request_id=%s stage=external_embed embedded=0 failed=%d reason=vector_count",
            get_request_id(),
            len(candidates),
        )
        raise ValueError("Embedding provider returned an unexpected vector count")
    logger.info(
        "External embedding request_id=%s stage=external_embed embedded=%d failed=0",
        get_request_id(),
        len(candidates),
    )
    query_vector = vectors[0]
    ranked: list[dict] = []
    for candidate, vector in zip(candidates, vectors[1:]):
        similarity = _cosine(query_vector, vector)
        relevance = cosine_to_semantic_relevance(similarity)
        semantic = 0.0 if relevance is None else relevance
        deterministic = score_external_candidate(
            candidate, preferred_genres, reading_preferences
        )
        # Hard constraint: any avoided-content match rejects the candidate
        # entirely, regardless of semantic relevance.
        if deterministic.score == 0.0 and deterministic.avoided_matches:
            continue
        # Insufficient evidence: no premise/description means exclusions and
        # relevance cannot be verified ("not verified" is not "safe").
        if deterministic.matching_evidence and deterministic.matching_evidence[
            0
        ].startswith("insufficient evidence"):
            logger.info(
                "External candidate rejected request_id=%s stage=external_insufficient_evidence candidate_id=%s",
                get_request_id(),
                candidate.candidate_id,
            )
            continue
        hybrid = max(
            0.0,
            min(
                100.0,
                0.70 * semantic + 0.30 * deterministic.positive_score,
            ),
        )
        logger.info(
            "External candidate score request_id=%s stage=external_candidate_score candidate_id=%s semantic=%.2f deterministic=%.2f hybrid=%.2f threshold=%.2f",
            get_request_id(),
            candidate.candidate_id,
            semantic,
            deterministic.positive_score,
            hybrid,
            EXTERNAL_MIN_HYBRID,
        )
        ranked.append(
            {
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
                    "review_source_domains": list({
                        s.get("registrable_domain") or s.get("source")
                        for s in candidate.review_snippets
                        if isinstance(s, dict) and (s.get("registrable_domain") or s.get("source"))
                    }),
                    "review_count": len(candidate.review_snippets),
                },
                "score": round(hybrid, 2),
                "explanation": (
                    "Discovered online via Open Library; not yet in the local catalog."
                ),
                "matching_preferences": list(deterministic.matching_preferences),
                "matching_genres": list(deterministic.matching_genres),
                "matching_evidence": [
                    "external source: openlibrary",
                    *deterministic.matching_evidence,
                ],
            }
        )
    ranked.sort(key=lambda item: item["score"], reverse=True)
    ranked = ranked[:limit]
    logger.info(
        "External scoring request_id=%s stage=external_scores scored=%d semantic_gt0=%d deterministic_gt0=%d hybrid_gt0=%d",
        get_request_id(),
        len(ranked),
        sum(1 for item in ranked if item["score"] > 0),
        sum(1 for item in ranked if item["score"] > 0),
        sum(1 for item in ranked if item["score"] > 0),
    )
    return ranked


def search_with_agents(
    db: Session,
    user_id: int,
    query: str,
    limit: int = 10,
    *,
    index: ChromaBookIndex | None = None,
    crew_runner=None,
    evidence_provider=None,
    evaluation_runner=None,
) -> dict:
    """Run the local agent workflow and return grounded, hybrid-ranked books."""
    saved_genres, saved_preferences, eligible_books = get_recommendation_context(
        db, user_id
    )
    request_id = new_request_id()
    set_request_id(request_id)
    logger.info(
        "Discovery request_id=%s stage=request limit=%d query_chars=%d",
        request_id,
        limit,
        len(query.strip()),
    )
    logger.info(
        "Discovery request_id=%s stage=local_eligible count=%d",
        request_id,
        len(eligible_books),
    )
    # B1: extract current-query hard exclusions deterministically, before any
    # retrieval, so they apply even when the local pool/Chroma retrieval is
    # empty (external-only discovery) and even if Crew 1 never runs.
    query_exclusions = extract_query_exclusions(query)
    logger.info(
        "Discovery request_id=%s stage=query_exclusions terms=%s",
        request_id,
        query_exclusions,
    )

    vector_index = index or get_chroma_book_index()
    extracted = ExtractedPreferences()
    retrieval: dict[int, float] = {}
    candidates: list = []
    ranked: list = []

    # Local discovery runs only when the eligible MySQL pool is non-empty.
    # External discovery below still runs when it is empty.
    if eligible_books:
        vector_index.sync_books(_all_catalog_books(db))
        initial_retrieval = vector_index.search(
            query,
            [book.id for book in eligible_books],
            min(len(eligible_books), max(settings.ai_candidate_pool_size, limit)),
        )
        # Work-level dedupe at retrieval: alternate editions collapse to the
        # best-supported record before Crew 1 / ranking ever see them.
        initial_retrieval = dedupe_similarities(
            initial_retrieval, {book.id: book for book in eligible_books}
        )
        if initial_retrieval:
            logger.info(
                "Discovery request_id=%s stage=chroma_retrieval count=%d",
                request_id,
                len(initial_retrieval),
            )
            runner = crew_runner or run_discovery_crew
            extracted, selected_ids, crew_retrieval = runner(
                query,
                eligible_books,
                index=vector_index,
                retrieved_ids=list(initial_retrieval),
            )
            if not crew_retrieval:
                raise ValueError(
                    "CrewAI discovery agent did not use the catalog search tool"
                )
            allowed_ids = set(initial_retrieval) & set(crew_retrieval)
            selected = [book_id for book_id in selected_ids if book_id in allowed_ids]
            retrieval = crew_retrieval
            selected = [book_id for book_id in selected if book_id in retrieval]
            if not selected:
                # Keep vector search useful if the model returns unusable IDs,
                # while still restricting results to Chroma-returned records.
                selected = [
                    book_id
                    for book_id in initial_retrieval
                    if book_id in retrieval
                ]
            book_by_id = {book.id: book for book in eligible_books}
            candidates = [
                book_by_id[book_id]
                for book_id in selected
                if book_id in book_by_id
            ]
            if candidates:
                local_genres, local_preferences = merge_preferences(
                    saved_genres, saved_preferences, extracted
                )
                local_preferences["content_to_avoid"] = merge_content_to_avoid(
                    local_preferences.get("content_to_avoid"), query_exclusions
                )
                ranked = rank_books(
                    query,
                    candidates,
                    local_genres,
                    local_preferences,
                    embedding_provider=None,
                    limit=max(len(candidates), limit),
                    similarity_by_book_id=retrieval,
                )
                scored_ids = {item["book"].id for item in ranked}
                candidates = [
                    book for book in candidates if book.id in scored_ids
                ]

    genres, preferences = merge_preferences(
        saved_genres, saved_preferences, extracted
    )
    # Same current-query exclusions govern external discovery/ranking and
    # final selection, including the external-only path where Crew 1 and
    # preference extraction never ran.
    preferences["content_to_avoid"] = merge_content_to_avoid(
        preferences.get("content_to_avoid"), query_exclusions
    )

    # Ephemeral external discovery (never persisted). Failure degrades to local.
    external_candidates: list[ExternalCandidate] = []
    logger.info(
        "Discovery request_id=%s stage=crew1_candidates count=%d",
        request_id,
        len(candidates),
    )
    try:
        external_queries = build_external_queries(query, extracted)
        logger.info(
            "Discovery request_id=%s stage=external_queries count=%d chars=%s",
            request_id,
            len(external_queries),
            [len(item) for item in external_queries],
        )
        external_candidates = external_search(
            external_queries, min(5, max(limit, 3))
        )
    except Exception as exc:
        logger.warning(
            "External discovery failed error_type=%s", type(exc).__name__
        )
        external_candidates = []
    logger.info(
        "Discovery request_id=%s stage=external_raw count=%d",
        request_id,
        len(external_candidates),
    )

    # Deep Tavily research: Search + Extract original pages for verified evidence.
    tavily_candidates: list[ExternalCandidate] = []
    if settings.tavily_enabled and settings.tavily_api_key:
        try:
            from backend.services.web_discovery_service import (
                _TavilyBudget,
                _get_tavily_ledger,
                _tavily_extract,
                _tavily_search,
            )

            tavily_budget = _TavilyBudget(settings, ledger=_get_tavily_ledger())
            tavily_queries = _build_tavily_queries(query, extracted, genres, preferences)
            search_results = _tavily_search(
                tavily_queries,
                tavily_budget,
                timeout=settings.web_discovery_timeout_seconds,
                search_depth="basic",
            )
            # Select promising original novel pages for extraction (cap at budget).
            extract_urls: list[str] = []
            seen_urls: set[str] = set()
            for result in search_results:
                url = result["url"]
                if url in seen_urls or len(extract_urls) >= tavily_budget.extracts_remaining:
                    continue
                seen_urls.add(url)
                extract_urls.append(url)
            extracted_pages = _tavily_extract(
                extract_urls,
                tavily_budget,
                timeout=settings.web_discovery_timeout_seconds,
            )
            for result in search_results:
                url = result["url"]
                page = extracted_pages.get(url)
                candidate = _build_tavily_candidate(result, page, genres, preferences)
                if candidate:
                    tavily_candidates.append(candidate)
        except Exception as exc:
            logger.warning(
                "Tavily deep research failed request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            tavily_candidates = []
    logger.info(
        "Discovery request_id=%s stage=tavily_raw count=%d",
        request_id,
        len(tavily_candidates),
    )

    web_candidates: list[ExternalCandidate] = []
    if settings.web_discovery_enabled:
        try:
            web_candidates = web_discovery_search(
                external_queries, min(5, max(limit, 3))
            )
        except Exception as exc:
            logger.warning(
                "Web discovery failed request_id=%s error_type=%s",
                request_id,
                type(exc).__name__,
            )
            web_candidates = []
    logger.info(
        "Discovery request_id=%s stage=web_raw count=%d",
        request_id,
        len(web_candidates),
    )
    external_candidates = [*external_candidates, *web_candidates, *tavily_candidates]
    external_raw_count = len(external_candidates)

    seen_external: set[str] = set()
    unique_external: list[ExternalCandidate] = []
    for candidate in external_candidates:
        if candidate.candidate_id in seen_external:
            continue
        seen_external.add(candidate.candidate_id)
        unique_external.append(candidate)
    local_keys = {_normalize_title_author(book.title, book.author) for book in candidates}
    external_candidates = [
        candidate
        for candidate in unique_external
        if _normalize_title_author(candidate.title, candidate.author) not in local_keys
    ]
    external_candidates = _merge_external_duplicates(external_candidates)
    before_relevance = len(external_candidates)
    relevant_external: list[ExternalCandidate] = []
    for candidate in external_candidates:
        accepted, reason, evidence = _external_relevance_decision(
            candidate, genres, preferences
        )
        logger.info(
            "External relevance request_id=%s stage=external_relevance candidate_id=%s decision=%s reason=%s title=%s author=%s subjects=%s has_description=%s preferred_genre_match=%s multiword_preference_match=%s decisive_markers=%s ambiguous_markers=%s",
            request_id,
            evidence["candidate_id"],
            "accepted" if accepted else "rejected",
            reason,
            evidence["title"],
            evidence["author"],
            evidence["subjects"],
            evidence["has_description"],
            evidence["preferred_genre_match"],
            evidence["multiword_preference_match"],
            evidence["decisive_markers"],
            evidence["ambiguous_markers"],
        )
        if accepted:
            relevant_external.append(candidate)
    external_candidates = relevant_external
    # Evidence gate: candidates without any description or premise cannot be
    # verified and must not be presented as recommendations.
    evidenced_external: list[ExternalCandidate] = []
    for candidate in external_candidates:
        description = getattr(candidate, "description", None) or ""
        premise = getattr(candidate, "premise", None) or ""
        if not description.strip() and not premise.strip():
            continue
        evidenced_external.append(candidate)
    external_candidates = evidenced_external
    logger.info(
        "Discovery request_id=%s stage=evidence_gate retained=%d",
        request_id,
        len(external_candidates),
    )
    external_ranked = _rank_external(
        query,
        external_candidates,
        get_embedding_provider(),
        limit,
        genres,
        preferences,
    )
    before_zero_gate = len(external_ranked)
    thresholded_external: list[dict] = []
    for item in external_ranked:
        score = item["score"]
        accepted = score >= EXTERNAL_MIN_HYBRID
        logger.info(
            "External threshold request_id=%s stage=external_threshold candidate_id=%s score=%.2f threshold=%.2f decision=%s",
            request_id,
            item["external_book"]["candidate_id"],
            score,
            EXTERNAL_MIN_HYBRID,
            "accepted" if accepted else "rejected",
        )
        if accepted:
            thresholded_external.append(item)
    external_ranked = thresholded_external
    external_survivor_ids = {
        item["external_book"]["candidate_id"] for item in external_ranked
    }
    logger.info(
        "Discovery request_id=%s stage=external_zero_gate excluded=%d retained=%d",
        request_id,
        before_zero_gate - len(external_ranked),
        len(external_ranked),
    )

    if not candidates and not external_survivor_ids:
        return {"recommendations": [], "mode": "agentic", "message": None}

    get_evidence = (
        evidence_provider
        or _default_evidence_provider()
        or (lambda _book: CandidateEvaluationEvidence())
    )
    # Enrich only the top `limit` ranked local candidates with (possibly paid)
    # source evidence. External candidates receive empty evidence (no API.SH).
    evidence_limit_ids = {item["book"].id for item in ranked[:limit]}
    evaluation_inputs = []
    for book in candidates:
        if book.id in evidence_limit_ids:
            evidence = CandidateEvaluationEvidence.model_validate(get_evidence(book))
        else:
            evidence = CandidateEvaluationEvidence()
        evaluation_inputs.append(build_evaluation_input(book, evidence))
    for candidate in external_candidates:
        if candidate.candidate_id in external_survivor_ids:
            evaluation_inputs.append(build_external_evaluation_input(candidate))

    ranked_all = ranked + external_ranked
    # Work-level dedupe across the combined local+external pool, before
    # Crew 2 selection: one edition per work wins a slot.
    ranked_all = dedupe_ranked_items(ranked_all)
    representative_ids = {
        (
            item["external_book"]["candidate_id"]
            if isinstance(item.get("external_book"), dict)
            else str(item["book"].id)
        )
        for item in ranked_all
    }
    evaluation_inputs = [
        candidate
        for candidate in evaluation_inputs
        if str(candidate.book_id) in representative_ids
    ]

    # Limit candidates passed to Crew 2 to control latency.
    # Only the top _MAX_CREW2_CANDIDATES by hybrid score are evaluated and ranked,
    # since only `limit` results are returned to the user anyway.
    crew2_limit = min(_MAX_CREW2_CANDIDATES, limit)
    evaluation_inputs_limited = evaluation_inputs[:crew2_limit]
    ranked_all_limited = ranked_all[:crew2_limit]

    logger.info(
        "Discovery request_id=%s stage=crew2_inputs count=%d local=%d external=%d (limited to %d)",
        request_id,
        len(evaluation_inputs_limited),
        len(candidates),
        len(external_survivor_ids),
        crew2_limit,
    )
    evaluation_executor = evaluation_runner or run_evaluation_and_recommendation_crew
    preference_context = {
        "preferred_genres": genres,
        "reading_preferences": preferences,
    }
    evaluations, rationales, analyst_order = evaluation_executor(
        query, preference_context, evaluation_inputs_limited, ranked_all_limited
    )
    logger.info(
        "Discovery request_id=%s stage=evaluations count=%d analyst_order=%d",
        request_id,
        len(evaluations),
        len(analyst_order),
    )
    # Validate against the limited set that was actually passed to Crew 2
    limited_candidate_ids = {candidate.book_id for candidate in evaluation_inputs_limited}
    if set(evaluations) != limited_candidate_ids or len(evaluations) != len(limited_candidate_ids):
        raise ValueError("Evaluation result is missing or added candidate IDs")
    if set(analyst_order) != limited_candidate_ids or len(analyst_order) != len(limited_candidate_ids):
        raise ValueError("Recommendation ranking is missing or added candidate IDs")
    if set(rationales) != limited_candidate_ids:
        raise ValueError("Recommendation rationales are missing or added candidate IDs")

    # Build lookup from full ranked list for response assembly
    ranked_by_id = {item["book"].id: item for item in ranked}
    for item in external_ranked:
        ranked_by_id[item["external_book"]["candidate_id"]] = item
    candidate_by_id = {candidate.book_id: candidate for candidate in evaluation_inputs}
    recommendations = []
    for rank_position, book_id in enumerate(analyst_order[:limit], start=1):
        item = ranked_by_id[book_id]
        candidate = candidate_by_id[book_id]
        item["source_reference"] = {
            "source": candidate.source,
            "external_id": candidate.external_id,
            "url": candidate.source_reference_url,
        }
        item["analyst_rank"] = rank_position
        item["evaluation"] = build_suitability_evaluation(
            candidate, evaluations[book_id]
        )
        item["explanation"] += (
            " Recommendation Analyst's personal-suitability rationale (inference): "
            + rationales[book_id]
        )
        recommendations.append(item)
    logger.info(
        "Discovery request_id=%s stage=response count=%d",
        request_id,
        len(recommendations),
    )
    return {"recommendations": recommendations, "mode": "agentic", "message": None}
