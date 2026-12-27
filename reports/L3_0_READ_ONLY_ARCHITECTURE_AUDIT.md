# Phase L3.0 — Read-Only Architecture Audit

Date: 2026-12-11
Mode: **READ-ONLY.** No project files modified/created/deleted other than this report,
no `.env`/config access (code defaults read from source), no DB writes/migrations,
no live/metered calls, no installs, no Git mutations. Evidence is code inspection only;
**no performance values were measured in this audit** (see §9).

## 1. Executive summary

NovelNexus today is a **flag-switched, four-mode recommendation system** behind one
endpoint. With the code defaults in `backend/core/config.py` (all smart-path flags
`False`), the active path is fully deterministic and makes **zero LLM calls**: regex/lexicon
query parsing → MySQL catalog load → `score_book` scoring → work dedupe → templated
explanations. CrewAI is **not** in the default path, but remains fully wired behind
`agentic_discovery_enabled` (two sequential crews, ≥4 LLM tasks per request, plus
Tavily tools). A deterministic live-research orchestrator (L1) sits behind
`live_research_enabled` with parallel Open Library/Tavily legs, hard/soft deadlines,
ledger-controlled Tavily spend, and at most one optional LLM rerank call.

Deployment reality: MySQL is authoritative everywhere and Chroma is a rebuildable
derived index, which is good news. The blockers for an ephemeral/stateless host are
local-filesystem and in-process state: the Docker image does **not** install the AI
extras (`requirements-ai.txt`: crewai/chromadb/fastembed), Chroma persist dir,
FastEmbed model cache, and JSON credit ledgers are relative local paths, rate limiting
and Google OAuth state are in-memory (single-process assumption), and file logging
writes to a local `logs/` directory. Instrumentation measures total HTTP latency
(logs only) and live-research elapsed time, but has no per-stage latency breakdown.

## 2. Actual end-to-end request flow

```mermaid
flowchart TD
    A["Streamlit UI<br/>frontend/app.py:892-913 form submit"] --> B["api_client.search_recommendations<br/>frontend/services/api_client.py:201"]
    B --> C["POST /api/v1/recommendations/search<br/>backend/api/recommendations.py:30 search_catalog_recommendations<br/>auth + rate limit 20/60s/user"]
    C --> D["search_recommendations<br/>backend/services/semantic_recommendation_service.py:213"]
    D --> E1["extract_query_exclusions<br/>query_preferences.py:209"]
    D --> E2["extract_query_positive_preferences<br/>query_preferences.py:330"]
    D --> F{"live_research_enabled?"}
    F -->|yes| G["run_live_research (research_orchestrator.py:185)<br/>catalog leg + parallel OpenLibrary/Tavily legs<br/>ThreadPool ≤4, soft 25s / hard 45s"]
    G --> G2{"non-empty?"}
    G2 -->|no / exception| H
    G2 -->|yes| R["RecommendationSearchResponse<br/>mode=live_research + research_status"]
    F -->|no| H{"agentic_discovery_enabled?"}
    H -->|yes| I["search_with_agents (agentic_discovery_service.py:1384)<br/>sync_books → Chroma search → Crew1 → external → Crew2"]
    I -->|exception| J
    I -->|ok| R2["mode=agentic"]
    H -->|no| J{"semantic_recommendations_enabled?"}
    J -->|no| K["get_recommendations (recommendation_service.py:90)<br/>deterministic score_book over all eligible DB books"]
    K --> R3["mode=deterministic_fallback (default today)"]
    J -->|yes| L["rank_books (semantic_recommendation_service.py:119)<br/>local FastEmbed batch embed + cosine + score_book blend 70/30"]
    L -->|exception| K
    L --> R4["mode=semantic"]
```

Verified trace details:

- **Frontend entry**: `frontend/app.py:892-913` (`semantic_novel_search_form`; second call site at `:1297`) → `frontend/services/api_client.py:201 search_recommendations()` → `request()` (`:36`, base `API_BASE_URL` from `frontend/config.py` env `NOVELNEXUS_API_URL`, timeout 120s for this endpoint `:18`, 15s default). Auth via Bearer JWT header (`:43-44`).
- **API endpoint**: `backend/main.py:41` includes router at `/api/v1`; `backend/api/recommendations.py:30-43` `POST /search` (`search_catalog_recommendations`), auth dependency `get_current_user`, rate limit `get_recommendations_search_rate_limit` (20 req/60s/user, `backend/core/rate_limit.py:35`). `GET /` (`:20`) is the profile-only deterministic list.
- **Query parsing (all modes, deterministic)**: `extract_query_exclusions` (`backend/services/query_preferences.py:209`) and `extract_query_positive_preferences` (`:330`, fixed genre/theme lexicon incl. L2.5 protagonist/platform/status phrases) run first in `search_recommendations` (`semantic_recommendation_service.py:225-228`). Saved profile comes from MySQL in `get_recommendation_context` (`recommendation_service.py:51`); query soft prefs merge over profile (`:101-129`), exclusions over `content_to_avoid` (`:130-135`).
- **Candidate retrieval**: default = all MySQL books not in the user's library (`get_recommendation_context:76-86`, `selectinload` genres/themes/tags — note: **not** `book_details` eager-loaded here; L2.5 metadata access is lazy via relationship on access). Semantic mode adds local embeddings. Agentic mode pre-syncs Chroma from DB (`agentic_discovery_service.py:1431`) and searches it. Live mode runs catalog + OpenLibrary + Tavily legs.
- **Filtering/ranking**: `score_book` (`backend/services/recommendation_scoring.py:212`, hard-avoid → score 0/exclude, category weights genres .30/themes .40/tones .10/pacing .10/length .10, metadata-aware structured matching), `rank_sort_key` + `dedupe_ranked_items` (`semantic_recommendation_service.py:206-210`), work dedupe (`backend/services/work_dedupe.py`).
- **LLM invocation**: only in agentic mode (CrewAI, §5) and optional live-research rerank (§5). Default/semantic modes: none.
- **Response formatting**: `RecommendationSearchResponse` (`backend/schemas/recommendation.py:77-86`, `mode` ∈ agentic/semantic/deterministic_fallback/live_research, additive `research_status`); items `RecommendationResponse` (`:35-61`, exactly one of `book`/`external_book`, templated `explanation`, `matching_evidence` provenance strings). Frontend renders `mode=="agentic"` caption specially (`frontend/app.py:922`).

## 3. Existing architecture and component inventory

| Component | Location | Role |
|---|---|---|
| Streamlit frontend (monolith) | `frontend/app.py` (~1646 lines), `frontend/services/api_client.py`, `frontend/services/auth_store.py` | UI + server-side HTTP client; `frontend/pages/*.py` are empty stubs |
| FastAPI app | `backend/main.py` | Routers, request-logging + rate-limit-header middleware, `/health`, `/health/database`; **no lifespan, workers, or schedulers** |
| API layer | `backend/api/{auth,profile,books,library,recommendations}.py`, `backend/api/deps.py` | AuthN (JWT/Google OAuth), CRUD, search entry |
| Orchestrator (flag router) | `semantic_recommendation_service.search_recommendations:213` | Branch selection + degradation contract |
| Deterministic ranker | `recommendation_service.get_recommendations:90`, `recommendation_scoring.score_book:212` | Default path; profile+query prefs over DB catalog |
| Semantic ranker | `semantic_recommendation_service.rank_books:119`, `semantic_embedding.FastEmbedProvider` | Local FastEmbed cosine blend (70%) + deterministic (30%) |
| Live-research orchestrator | `research_orchestrator.run_live_research:185`, `_llm_rerank:109` | Deterministic parallel legs, deadlines, Tavily ledger |
| Agentic (CrewAI) | `agentic_discovery_service.search_with_agents:1384`, `run_discovery_crew:844`, `run_evaluation_and_recommendation_crew:954` | 2 sequential crews, tools for Chroma/Tavily/web |
| Web discovery | `web_discovery_service.py` (`_tavily_search:449`, `_tavily_extract:583`, `_TavilyBudget`, `web_search_many`), `tavily_ledger.py` | Tavily search/extract with credit ledger; direct fetch adapters (`site_adapters.py`, `source_adapters.py`) |
| LLM factory (CrewAI-bound) | `llm_provider.create_llm:113` | ollama/groq/gemini via CrewAI `LLM` (LiteLLM), temp=0 |
| DB layer | `backend/core/database.py` (SQLAlchemy `mysql+pymysql`, utf8mb4, `pool_pre_ping`), `database/models/{book,book_details,user,user_profile,library,catalog_metadata}.py` | MySQL authoritative store |
| Vector index | `chroma_book_index.ChromaBookIndex.sync_books:59`, `build_book_document` (`semantic_recommendation_service.py:53`) | Hash-incremental Chroma upsert; used only by agentic path |
| Infra support | `core/rate_limit.py` (in-memory), `core/http_logging.py`, `core/logging_config.py` (rotating file `logs/`), `core/config.py` (pydantic-settings) | Cross-cutting |

## 4. Active versus inactive components (code defaults, `backend/core/config.py`)

**Active by default**: deterministic fallback (`get_recommendations` — because semantic
is off), MySQL catalog/profile/library, rule-based query parsing, JWT auth + in-memory
rate limiting, HTTP duration logging.

**Inactive by default** (flag = `False` at `config.py:37,42,67,69,88`): semantic
embeddings (`semantic_recommendations_enabled`), CrewAI agentic discovery
(`agentic_discovery_enabled`), web discovery/Tavily (`web_discovery_enabled`,
`tavily_enabled`), live research (`live_research_enabled`, `live_research_llm_enabled`),
Royal Road evidence (`royalroad_evidence_enabled:106`), direct scraping
(`direct_scraping_enabled`). **Exa: no code references exist** (grep-verified; fully
removed/deferred). Default `ai_provider="ollama"` (`config.py:44`) matters only when
agentic mode is enabled.

*Inference*: production behavior depends entirely on deployment env values, which this
audit did not read (`.env` untouched by design). Compose defaults also ship all-off
(`docker-compose.yml:39,42`).

## 5. LLM call analysis

**Verified facts**

- Default (deterministic) and semantic modes: **0 LLM calls**. Semantic mode embeds
  locally (1 batch: query + every candidate document, `rank_books:144-149`).
- Agentic mode (`search_with_agents:1384`): Crew1 `run_discovery_crew:844` = 2 sequential
  Tasks — Preference Analyst (`max_iter=3`, structured `ExtractedPreferences` output) and
  Discovery Researcher (`max_iter=3`, tools: Chroma search, external tool, Tavily search,
  Tavily extract). Crew2 `run_evaluation_and_recommendation_crew:954` = 2 sequential
  agents (Evaluation, Recommendation; exact-once ID validation). **Minimum 4 LLM tasks
  per request**; tool loops multiply invocations within `max_iter` bounds; CrewAI/LiteLLM
  internal retries are framework defaults (**inference**: `llm_provider.py` configures
  no timeout, retry, or max-token settings — only provider/model/key + temperature=0,
  Groq JSON-mode/cache-breakpoint workarounds `:25-84`).
- Live-research mode: **≤1 LLM call** (`_llm_rerank:109`, direct `requests.post` to Groq
  `api.groq.com/openai/v1/chat/completions:115` or OpenRouter `:120` fallback, `timeout=5`
  `:160`, `max_tokens=200`, ID-validated, failure = keep deterministic order). Only when
  `live_research_llm_enabled` and before the soft deadline (`:330-335`). Note this path
  bypasses `llm_provider.create_llm` entirely (raw HTTP).
- Sequential vs concurrent: agentic crews are **sequential** (Crew1 → deterministic
  external leg → Crew2 `_MAX_CREW2_CANDIDATES=8` cap, `:75`). Live research is
  **concurrent** (`ThreadPoolExecutor` ≤ `live_research_max_concurrency`=4, `:280`).
  `web_search_many` fetches concurrently (bounded, `web_discovery_service.py:818+`).
  FastAPI `def` endpoints run in Starlette's threadpool; the 120s frontend timeout is
  the only agentic-mode bound (**verified in code** `api_client.py:18`; comment `:73`).
- Timeouts/retries elsewhere: web/Tavily requests take `settings.web_discovery_timeout_seconds`
  (=10, `config.py:98`) plumbed as `timeout=` (`web_discovery_service.py:458,590`);
  OpenLibrary/Tavily legs clamp to remaining hard-deadline budget (`research_orchestrator.py:236,260`);
  no application-level retry loops were found in these paths (grep-verified absence in
  audited files; framework-internal retries excluded).

**Deterministic stages**: query parsing (exclusions + lexicon prefs), profile merge,
catalog load, `score_book`, ranking/dedupe, explanation templating, live-research
orchestration/verification-scoring, Tavily budgeting, Chroma sync/search.
**LLM-required stages**: only agentic preference extraction/candidate selection/evaluation/
ranking and the optional live rerank.

## 6. Database and Chroma deployment assessment

- **MySQL is authoritative in every mode.** Candidates are always MySQL `Book` rows
  (`get_recommendation_context:76`); Chroma stores only derived documents keyed by
  `str(book.id)` with `book_id`/`source`/`document_hash` metadata; agentic results map
  IDs back to DB objects (`agentic_discovery_service.py:1471-1476`). External candidates
  (OpenLibrary/Tavily/web) are ephemeral `ExternalCandidate`s, never persisted
  (orchestrator docstring `research_orchestrator.py:21`; verified no catalog writes in
  search paths). `book_details` (1:1, L2.2) is read via relationship; schema head
  `0005_book_details` (verified L2.3).
- **Chroma sync**: lazy, hash-incremental (`sync_books:59` — unchanged docs not
  re-embedded; L2.4 measured 49 vectors, rerun embeds 0). Only the agentic path syncs
  (`:1431`); semantic mode ignores Chroma and re-embeds all documents per request.
- **Persistence assumptions (ephemeral-host hazards, verified in code/config)**:
  `chroma_persist_directory="chroma_data"` (`config.py:60`, relative local path);
  FastEmbed cache `models/fastembed` (`:38`) — model present locally today, absent on a
  fresh host (first semantic request would download or fail offline: *inference* from
  lazy-load code `semantic_embedding.py:26-39`); file ledgers
  `data/tavily_credit_usage.json` (`:83`) and `data/royalroad_credit_usage.json` (`:112`)
  with documented single-process assumptions (`tavily_ledger.py`); rotating file logs
  under repo-local `logs/` (`logging_config.py:75,119`); in-memory rate limiter
  (`rate_limit.py:39-50`, docstring "single-process"), in-memory Google OAuth state
  (`google_oauth_service.py` monotonic-expiry dicts). Dockerfile CMD runs a **single**
  uvicorn process (no `--workers`, `Dockerfile:29`) — consistent with those assumptions.
- **DB access pattern risk**: every search loads the **entire eligible catalog**
  (`get_recommendation_context:76-86`) — fine at 49 books, O(catalog) per request
  (inference for scale). `pool_pre_ping=True` (`database.py:23`) helps stale connections.

## 7. Provider integration assessment

| Provider | Status (verified) | Testable without paid/live call? |
|---|---|---|
| Ollama (local) | `create_llm` branch `ollama/{model}` (`llm_provider.py:134-138`), default provider; required only for agentic mode; compose points at `host.docker.internal:11434` (`docker-compose.yml:40`) | Yes if a local Ollama server exists — **not invoked in this audit** |
| Groq | CrewAI branch (`:140-153`, JSON-mode patch) + direct-HTTP rerank primary (`research_orchestrator.py:113-117`) | Config/validation only (`_require_api_key:103`); mocked in tests |
| Gemini | CrewAI branch (`:155-167`) only | Config/validation only |
| OpenRouter | **Rerank fallback only** (`research_orchestrator.py:118-122`, model `openrouter/free` default `config.py:94`); not in `create_llm` | Config only |
| Tavily | `_tavily_search/_tavily_extract` (`web_discovery_service.py:449,583`), ledger-budgeted, flag+key gated; tools also exposed to Crew1 discovery agent | Mocked tests exist (`tests/test_tavily_deep_research.py`); live smoke was separately approved in L1 (not this audit) |
| Exa | **Absent** — zero references in `backend/` (grep-verified) | n/a |

Fallback behavior: every mode degrades to deterministic ranking on exception
(`search_recommendations:247-251,257-266,314-324`); live research returns
partial/degraded status instead of failing (`research_orchestrator.py:337-340`).

## 8. Deployment blockers and risks (ranked)

1. **HIGH — Docker image lacks AI extras.** `Dockerfile:20` installs only
   `requirements.txt`; `crewai/chromadb/fastembed` live in `requirements-ai.txt`
   (verified present, unpinned ranges). Enabling agentic/semantic/Chroma features in
   the shipped image fails at first lazy import/use. (Mitigated today only because
   those flags default off.)
2. **HIGH — Local-filesystem state.** Chroma dir, FastEmbed model cache, both credit
   ledgers, and `logs/` are relative paths; nothing in compose declares volumes for
   them (only `mysql_data`, `docker-compose.yml:16,66`). Ephemeral host ⇒ lost index/
   cache/ledgers (index/model rebuildable from DB/download; ledgers not reconstructible —
   quota integrity risk). (*Inference* on severity per host platform.)
3. **HIGH — Single-process in-memory state.** Rate limiter + Google OAuth state/session
   stores are process-local; horizontal scaling breaks rate limits and can strand OAuth
   callbacks. Uvicorn runs 1 worker by default.
4. **MEDIUM — Ollama coupling.** Agentic mode with default provider requires a reachable
   Ollama server (host-special in compose); a cloud host must switch provider or run a
   sidecar (memory: model + FastEmbed CPU + Chroma in one process/container).
5. **MEDIUM — Agentic latency/no timeouts.** No LLM timeout configured; only frontend
   120s client timeout bounds CrewAI runs; crews are sequential and tool-assisted.
6. **MEDIUM — Whole-catalog load per request.** `get_recommendation_context` fetches all
   eligible books + relations each search; semantic mode additionally embeds every
   document per request. Scales linearly with catalog/requests.
7. **LOW — Frontend is a Streamlit monolith** (`frontend/app.py`, 1646 lines) with
   server-side sessions; fine for a spike, not a multi-user production front door.
   No CORS middleware exists (backend is API-internal; Streamlit is server-side —
   verified `main.py` has no CORS, consistent with prior audits).
8. **LOW — `alembic upgrade head` runs at backend container start** (`docker-compose.yml:47`)
   — convenient, but migration-on-boot is an operational risk to review for the spike.

## 9. Performance measurement gaps

**Measured today (verified in code)**: total HTTP duration per request incl. status,
log-only (`http_logging.py:22-48`, `duration_ms`); live-research total elapsed +
leg counts/status in one summary log (`research_orchestrator.py:345-351`); agentic
stage candidate **counts** with request-id correlation (`agentic_discovery_service.py:1401-1447,1511`)
but no stage durations; internal deadline enforcement via `time.monotonic`
(orchestrator/web-discovery).

**Not measured**: query-parsing latency; DB load latency; scoring time; embedding
batch time; Chroma query/sync time; per-LLM-call latency (CrewAI or rerank, beyond the
5s timeout); OpenLibrary/Tavily leg latencies in live mode (statuses only); candidate
counts in deterministic/semantic modes; queueing/threadpool saturation. **No metrics
system** (logs only; nothing aggregated or exposed). All other latency figures in prior
reports were one-off local measurements, not runtime instrumentation.

## 10. Recommended minimal architecture for L3.0.1 (recommendations, not implemented)

1. **Spike slice**: compose-style persistent host (or volume-backed single VM): MySQL 8 +
   backend (core image) + frontend, all AI flags **off** except optionally semantic —
   this exercises the already-default deterministic path with zero new dependencies.
2. Decide the AI-extras question explicitly: either add `requirements-ai.txt` to the
   image (with model cache baked or volume-mounted) or formally defer
   agentic/semantic-Chroma to a later phase; do not let lazy imports fail at runtime.
3. Externalize or consciously accept local state for the spike: volumes for
   `chroma_data/`, `models/fastembed`, `data/*ledger*.json`, `logs/`; single backend
   process; document that ledgers/rate-limits/OAuth state do not survive redeploys.
4. If live research is in spike scope: keep flags default-off, cap Tavily via existing
   ledger, prefer Groq/OpenRouter rerank off initially; require a local Ollama only if
   agentic mode is explicitly trialed (separate spike step, timed).
5. Add minimal instrumentation *before* load claims: per-stage timers around
   parse/DB/score/embed/retrieve/LLM legs (log-structured first; metrics later).
6. Keep the §2 mode contract (`RecommendationSearchResponse.mode`) as the spike's
   rollback surface: deterministic_fallback is the safe degradation target.

## 11. Verdicts per audit area

| Area | Verdict | Basis |
|---|---|---|
| 1. Request flow | **PASS WITH LIMITATIONS** | Fully traced with exact files/functions; limitation = four flag-selected modes behind one endpoint |
| 2. Orchestration / LLM usage | **PASS WITH LIMITATIONS** | Deterministic orchestrator exists (L1) and CrewAI is already non-default; agentic mode still has ≥4 unbounded-ish LLM tasks and no configured LLM timeouts |
| 3. Database & vector search | **PASS WITH LIMITATIONS** | MySQL authoritative, Chroma rebuildable/hash-incremental; local-disk persistence assumptions (§6) |
| 4. Providers | **PASS WITH LIMITATIONS** | Abstraction is partial (CrewAI-bound factory vs direct-HTTP rerank); OpenRouter rerank-only; Exa absent; safe flag defaults |
| 5. Deployment dependencies | **FAIL** (for ephemeral/stateless hosting as-is) | AI extras missing from image; filesystem + in-memory state; single-process assumptions (§8). Compose-on-persistent-host path is viable |
| 6. Performance instrumentation | **PASS WITH LIMITATIONS** | Total + live-research elapsed measured; no per-stage breakdown, no metrics pipeline (§9) |

*Facts vs inferences*: §2–§5/§7 are code-verified facts with file:line anchors;
scale/latency consequences marked "inference" are extrapolations from those facts;
§10 is recommendation only. Unavailable evidence: deployment `.env` values (not read,
by restriction), live provider behavior (no calls made), framework-internal CrewAI/
LiteLLM retry counts, and true production latency distributions (no instrumentation
exports). Git working tree was preserved: this audit created exactly one file
(`reports/L3_0_READ_ONLY_ARCHITECTURE_AUDIT.md`) and changed nothing else.
