# NovelNexus — Phase 3: Comprehensive Architecture, Recommendation Quality & Free Deployment Audit

**Date:** 2026-12-10 · **Type:** READ-ONLY audit. No code, schema, `.env`,
`.gitignore`, or data was modified to produce this report; no migrations,
imports, cloud resources, model downloads, training, or live/paid API calls
were made. The only file created is this report.

**Evidence labels used throughout**

- `[VERIFIED]` — directly observed this session (code read, tests run, live
  read-only SELECTs, git metadata).
- `[CODE]` — traced in code but not runtime-verified live (e.g. agentic path
  requires a live LLM, which was not called).
- `[EXTERNAL]` — official/vendor documentation retrieved 2026-12-10; free
  tiers change frequently, so treat numbers as dated.
- `[PROPOSAL]` — recommended future design, not implemented.
- `[RISK]` — known risk or unverified dependency.

**Supporting prior-phase evidence (not repeated in full):**
`PRE_MIGRATION_VALIDATION.md` (Phase 1 audit, bypasses B1–B12),
`RECOMMENDATION_INTELLIGENCE_BASELINE.md` + `RECOMMENDATION_BENCHMARK_PHASE2.json`
(Phase 2A), `PHASE2B1_IMPLEMENTATION_REPORT.md`,
`data/catalog_seed_50.json/.csv` + `reports/PHASE2C_CATALOG_AUDIT.md`.

**Test evidence this session:** full suite **434 passed, 0 failed** in 137s
(`pytest -q --basetemp=<approved-temp>`). A first run without `--basetemp`
showed 255 passed / 179 fixture *errors* caused by Windows `WinError 5`
permission failures on pytest's default temp root — an environment issue,
not test failures; with an allowed basetemp all 434 pass
(`crewai 1.15.32`, `chromadb 1.5.9`, `fastembed` import-verified).

---

## Executive summary

**Decision (Part 11 in full): adopt Option C-lite — a deterministic-first
hybrid pipeline (Option B core) with selective LLM use and *gated, optional*
external research — and retire the synchronous four-agent CrewAI crews from
the request path.** Database: Supabase PostgreSQL + pgvector (replaces both
MySQL and ChromaDB) after a measured proof-of-concept. Runtime: FastAPI +
Python worker on one Oracle Always-Free ARM VM; Next.js on Vercel Hobby for
the pilot (with eyes open about its 120s proxy timeout and non-commercial
restriction). LLM: provider abstraction over OpenAI-compatible HTTP, Groq
free (`openai/gpt-oss-120b`) as the current best free headroom, OpenRouter
`:free` as fallback, Ollama for local development only. Unsloth: **not now**
— revisit only after real feedback data exists.

Why, in one paragraph: the diagnosed quality problem is **not primarily the
ranking model**. `[VERIFIED]` The live catalog still contains **3 rows / 2
works** with **zero books linked to any genre/theme/tag**, so every retrieval
method is starved of candidates and metadata. Phase 2A measured Cradle on
20/20 offline prompts. The CrewAI layer multiplies inference calls (≥4 agents
plus tool loops) and structured-output fragility (upstream CrewAI issues
below) without any measured quality gain — the agentic path has **never been
benchmarked against a live LLM** because prior phases correctly forbade
credit-consuming calls. Meanwhile the deterministic/semantic paths now have
real correctness fixes (Phase 1 query exclusions, Phase 2B-1 morphology +
work dedupe + query-aware fallback) and 434 passing tests, but no feedback
loop, no history/novelty mechanism, and no full-text search. The cheapest
large quality win is therefore: **more verified metadata → hybrid retrieval
(FTS + pgvector + structured filters) → hard-constraint filtering → one
optional rerank/explain LLM call → feedback capture** — with CrewAI demoted
to an optional asynchronous research tool, not the synchronous engine.

**$0 feasibility verdict:** feasible for a low-traffic public pilot, but
three constraints bind hard and must be designed around: (1) OpenRouter free
is capped at **50 requests/day** without a ≥$10 credit purchase `[EXTERNAL]`
— Groq free (1,000 req/day, 200K tokens/day) `[EXTERNAL]` is the better
default free tier, and even that binds at ~50–200 substantive calls/day;
(2) Vercel Hobby **prohibits commercial use** and caps proxied external
requests at **120s** `[EXTERNAL]` — recommendation calls must be fast or
browser-direct to the backend; (3) Oracle Always-Free ARM was **halved to
2 OCPU / 12 GB** in June 2026 and idle instances may be reclaimed
`[EXTERNAL]` — the VM must be sized and monitored accordingly. None of
these block a pilot; all of them block pretending the stack is
production-grade without a future paid tier.

---

## Part 1 — Current architecture (verified inventory)

### 1.1 Repository state

`[VERIFIED]` Branch `main`, HEAD `fdc7490`; all Phase 1/2A/2B-1/2C work is
uncommitted in the working tree (28 changed/untracked entries at audit
start, plus this report). No commit/push was made by this audit.

### 1.2 Frontend (Streamlit)

- Single monolith: `frontend/app.py` (1,357 lines) implements **all** pages
  via an in-file page switch: Home (`:511`), Discover (`:647`), Your
  Recommendations (`:1254`), My Library (`:1465`), Profile (`:1561`), plus
  Login/Register (`:358`). `frontend/pages/*.py` (home, login, register,
  discover, recommendations, book_details, profile) exist but are **empty
  stubs (0 lines)**. `[VERIFIED]`
- API access via `frontend/services/api_client.py` (typed wrappers:
  register/login/Google session, books CRUD + Royal Road import, library,
  profile, recommendations search). Session persistence uses an opaque
  server-side sid store (`frontend/services/auth_store.py`, prior phase) —
  tokens are not kept in Streamlit session state across refresh. `[CODE]`
- Cover enrichment falls back to Google Books cover API in the frontend
  (`get_google_books_cover`, `app.py:193`). `[CODE]`
- No tests render the real Streamlit UI; frontend logic is covered only for
  the auth store (`tests/test_frontend_auth_store.py`).

### 1.3 Backend and API contracts

- FastAPI app factory in `backend/main.py:15-26` mounts 7 routers:
  auth, users, books, profile, library, recommendations, evaluations.
  **No CORS middleware** exists in backend code (only suggested in
  `DEPLOYMENT_AUDIT.md:96`) `[VERIFIED]` — currently fine because Streamlit
  calls server-to-server via `NOVELNEXUS_API_URL`.
- Recommendation entry: `POST /recommendations/search`
  (`backend/api/recommendations.py:30-43`, 20 req/60s/user rate limit,
  `search_recommendations` in
  `backend/services/semantic_recommendation_service.py:181`). Response model
  (`backend/schemas/recommendation.py`) supports exactly one of local
  `book` / `external_book` per item, with evidence fields for externals.
- Settings: `backend/core/config.py` (pydantic-settings, `.env`-driven;
  values never inspected by this audit). DB URL built for
  `mysql+pymysql` (`backend/core/database.py:10-18`).

### 1.4 MySQL schema and Alembic migrations

- Models: `books` (`database/models/book.py`), `genres`/`themes`/`tags` +
  association tables (`database/models/catalog_metadata.py`),
  `users`, `user_profiles`, `user_library_entries` +
  `user_preferred_genres` (`database/models/library.py`).
  `[VERIFIED]` **No protagonist, power-system, original-language,
  publication-status, platform, canonical-URL, feedback, history, or
  embedding columns/tables exist.**
- Live counts (read-only SELECTs this session): books **3**, users 13,
  profiles 6, library entries 1, genre rows 5 but **0 books linked to any
  genre**, themes 0, tags 0. `[VERIFIED]`
- Alembic chain: `0001_existing_schema_baseline` → `0002_library_and_preferences`
  → `0003_structured_book_metadata` → `0004_google_auth`
  (`alembic/versions/`). MySQL-specific DDL in baseline; no PostgreSQL
  dialect handling found. `[CODE]`
- Duplicate protection is **same-source only** in
  `backend/services/book_service.py:create_book` (normalized title+author
  or same-source `external_id`); DB unique constraint is
  `(source, external_id)`. Cross-source duplicates are possible — and
  occurred (*Sky Pride* ids 1+7). `[VERIFIED]`

### 1.5 ChromaDB and embeddings

- Persistent local Chroma (`backend/services/chroma_book_index.py:47-53`),
  collection `novelnexus_books`, live count 3 (ids 1,7,8). `[VERIFIED]`
- Embeddings: FastEmbed `BAAI/bge-small-en-v1.5`, dim 384
  (`backend/services/semantic_embedding.py:11`), lazy singleton with
  process-local cache `[CODE]`. Document text = title + author + genres +
  themes + description (no tags) `[CODE]`.
- Chroma is a *derived* index: MySQL remains source of truth; sync happens
  on book create/update/import paths. There is no embedding versioning —
  changing model/dim requires manual reindex and currently risks silent
  mismatch. `[CODE]`

### 1.6 CrewAI agents, crews, tools, flow

- Two crews, four agents in `backend/services/agentic_discovery_service.py`
  (1,617 lines): Crew 1 `run_discovery_crew` (`:824-1100`) =
  Preference Analyst (`:911`, produces structured preferences via
  `output_pydantic=StructuredPreferences`) → Discovery Researcher (`:932`,
  tools: `search_novel_catalog` once, `search_openlibrary`, `search_web`
  (Tavily/web), `extract_web_pages`, `get_royalroad_evidence`) →
  Evaluation Analyst (`:974`, per-candidate assessments, exact-once ID
  validation `:1086`). Crew 2 = Recommendation Analyst (`:1003`, final
  ordering with exact-once validation `:1092`, `analyst_order[:limit]`
  in `search_with_agents:1706`). `[CODE]`
- Mode order in `search_recommendations`:
  agentic (if `AGENTIC_DISCOVERY_ENABLED`) → semantic
  (`SEMANTIC_RECOMMENDATIONS_ENABLED`, hybrid 0.7 semantic / 0.3
  deterministic, cosine floor 0.65) → deterministic fallback.
  `[VERIFIED by code trace; agentic path not runtime-verified — no live LLM
  was called]`
- LLM plumbing: `backend/services/llm_provider.py` wraps LiteLLM for
  Ollama/Groq/Gemini (`:87-164`); `.env.example:43-54` defaults are
  Ollama `llama3.2`, Groq `openai/gpt-oss-120b`, Gemini `gemini-2.5-flash`.
  Tool-calling is required for Crew 1; models without reliable tool calls
  degrade to fallbacks. `[CODE]`

### 1.7 Recommendation services and ranking

- Deterministic scoring: `backend/services/recommendation_scoring.py`
  (`score_book:203`) over category weights (`CATEGORY_WEIGHTS:10`) with
  hard-avoidance (avoided term → score 0, rejected pre-ranking — Phase 1),
  morphological word-form families (Phase 2B-1, `:87` area), and
  evidence gates for externals (`score_external_candidate:366` returns 0
  on `insufficient evidence`).
- Query understanding (Phase 1): `backend/services/query_preferences.py`
  (`extract_query_exclusions:209`) deterministically parses
  exclude/no/avoid/`X-free`/male|female-protagonist-only phrasing and merges
  into effective `content_to_avoid` before retrieval
  (`agentic_discovery_service.py:1408`, `semantic_recommendation_service.py:198`).
  `[VERIFIED]`
- Work-level dedupe (Phase 2B-1): `backend/services/work_dedupe.py`
  (normalized title+author grouping, best-edition representative) applied
  in DB/Chroma/combined/semantic/agentic paths. `[VERIFIED via
  PHASE2B1_IMPLEMENTATION_REPORT.md + tests]`
- External ranking: `_rank_external` + `_external_relevance_decision`
  (category weights, hard constraints over
  title/premise/description/protagonist/tags/genres/`extracted_content`);
  Tavily-derived candidates no longer inherit preferred genres
  (`extracted_genres=[]`, Phase 1). `[CODE]`
- **No MMR/diversity reranking, no seen-before/history penalty, and no
  feedback table or endpoint exist** (grep-verified absence). `[VERIFIED]`

### 1.8 Profiles, preferences, library

- `UserProfile` (`database/models/user_profile.py`): JSON
  `reading_preferences` + `user_preferred_genres` join table; loaded per
  request to build preferences (genre weights, `content_to_avoid`, tone,
  pacing, length). `[CODE]`
- Library: `user_library_entries` with status enum
  (`Want to Read/Reading/Completed/On Hold/Dropped`), 1–5 rating,
  chapters_read, notes (`database/models/library.py:21-77`). **Ratings and
  library state are not fed into recommendation scoring** (no code path
  found by grep) — personalization is profile-forms only. `[VERIFIED]`

### 1.9 Authentication and Google OAuth

- Passwords: pwdlib `PasswordHash.recommended()` (Argon2id) at
  `backend/core/security.py:11`; HS256 JWT with integer `sub`. `[CODE]`
- Google Authorization Code Flow (prior phases):
  `backend/services/google_oauth_service.py` (single-use in-memory state,
  token exchange with error-code-only logging), `backend/api/auth.py`
  (`GET /auth/google/authorize`, `GET /auth/google/callback`,
  `POST /auth/google/session`, legacy `POST /auth/google` ID-token path),
  callback host fixed to `127.0.0.1`. Existing password accounts are
  **never auto-linked** on Google sign-in
  (`backend/services/auth_service.py`). `[CODE]`; live token-exchange error
  code remains unconfirmed (needs a live attempt; not performed).
- In-memory stores (OAuth state, frontend sid sessions, rate limiter) are
  single-process only `[VERIFIED by design]` — incompatible with multiple
  backend replicas without relocation to the DB/Redis.

### 1.10 External discovery providers and adapters

See Part 9 for the classified audit. Summary: Open Library public API
(`backend/services/external_book_source.py`), Tavily search/extract
(`backend/services/web_discovery_service.py:233-484`, budgeted:
~4 basic + 2 advanced searches, 8 extracts/request defaults), HTML site
adapters (`backend/services/site_adapters.py`: RoyalRoad, ScribbleHub,
Wattpad, FantasyBookReview, RFantasy-disabled), generic web fetch with
robots respect + blocked domains (reddit.com, goodreads.com),
Royal Road single-book importer (`backend/services/royalroad_service.py`).
Exa was fully removed in an earlier phase (grep-verified: no Exa code
remains). `[VERIFIED]`

### 1.11 Caching, rate limiting, logging, errors

- Caching: Tavily response cache (TTL 3600s defaults), RoyalRoad evidence
  cache, process-local embedding/query caches. **No Redis or other
  distributed cache; no HTTP response caching on recommendation
  endpoints.** `[CODE]`
- Rate limiting: in-memory per-user limiter (`backend/core/rate_limit.py`),
  `recommendations_search` 20/60s/user (`:35`). Single-process only.
  `[VERIFIED]`
- Logging: rotating file handler with aggressive redaction
  (`backend/core/logging_config.py:18-55` — tokens, emails, DB credentials,
  JWTs redacted), request-id correlation across services
  (`external_book_source.py:21-34`), stage-structured logs
  (`stage=query_exclusions`, `stage=agentic_*`, etc.). `[VERIFIED]`
- Errors: services degrade to fallbacks and log; API returns labeled
  fallbacks rather than 500s in the semantic path. Frontend has
  `friendly_error` mapping (`app.py:72`). `[CODE]`

### 1.12 Docker and deployment configuration

- `Dockerfile` (python:3.13-slim, non-root impossible — no `USER`
  directive, runs as root `[VERIFIED]`), `docker-compose.yml` (backend +
  Next.js scaffolding? No — backend + frontend Streamlit service,
  `env_file: .env`, healthchecks, named volumes for chroma/logs/models).
  `.dockerignore` correctly excludes `.env*`, `chroma_data`, `logs`,
  `tests`. `[VERIFIED]`
- No CI workflows exist (`.github/` absent). `[VERIFIED]`
- `DEPLOYMENT_AUDIT.md` contains a Cloudflare-tunnel deployment sketch
  (unimplemented suggestions, incl. the only CORS snippet in the repo).

### 1.13 Tests and benchmark infrastructure

- **434 tests pass** (this session; see header). Suites include:
  recommendations, semantic, agentic external, Tavily deep research
  (mocked HTTP, own Session — 18 tests), web discovery (19), Google OAuth,
  frontend auth store, Phase 1 quality (11+), Phase 2B-1 (word-forms,
  dedupe, fallback), RoyalRoad evidence. Test DB is SQLite/tmp-based;
  external HTTP is mocked. `[VERIFIED]`
- Benchmark: `RECOMMENDATION_BENCHMARK_PHASE2.json` — 50 prompts, 12
  categories, `baseline_subset_20` ids, expected preferences/exclusions per
  prompt, but **gold labels exist only for the 2 current works**
  (`gold_status` partial/unavailable per prompt); Precision@5/nDCG@5 are
  explicitly **not computable** until the catalog expands and titles are
  human-labeled. `[VERIFIED]`
- No latency/cost instrumentation harness beyond request-id stage logs;
  no CI gate runs the benchmark. `[VERIFIED]`

---

## Part 2 — Why recommendations are poor (critical investigation)

### 2.1 Root-cause ranking (evidence-based)

| # | Cause | Evidence | Severity |
|---|---|---|---|
| 1 | **Catalog starvation**: 3 rows / 2 works, 0 books with genres/themes/tags linked | Live SELECTs this session; Phase 2A baseline (Cradle 20/20 prompts) | **Critical — dominant** |
| 2 | **Metadata scarcity beats ranking**: deterministic scoring needs structured fields that are empty; Chroma docs are title+author+short desc only | `books_with_genres = 0/3`; Phase 2A deterministic baseline 0/20 empty (pre-2B-1) | **Critical** |
| 3 | **Semantic similarity mistaken for relevance**: raw query embedded as a document, compared to 91–577-char blurbs; 0.65 cosine floor passes generic matches; hybrid weights semantic 0.7 | `semantic_recommendation_service.py:181+`; Phase 2A observed hybrids 8.75–29.37 all passing | High |
| 4 | **No feedback/history/diversity mechanisms**: same titles recur unboundedly; library ratings never enter scoring | Grep-verified absence (no feedback table/endpoint; `rating` unused by scorers) | High |
| 5 | **Retrieval gates lose candidates**: external extraction/Tavily only fires under conditions (local pool non-empty etc. — Phase 1 B1), semantic path is embedding-only (B2: no FTS/keyword retrieval) | `PRE_MIGRATION_VALIDATION.md` B1–B12; code-traced flows | High |
| 6 | **Preference extraction is keyword/category based**: saved profile is form fields + JSON blob; query parsing is regex rules (Phase 1) — good for exclusions, weak for nuanced taste ("cozy", "grim but hopeful") | `query_preferences.py`; `profile_service.py` | Medium |
| 7 | **Hard/soft distinction now exists but is shallow**: avoided terms are hard (score 0); soft prefs are coarse category matches — no graded constraint model (must/should/could) | Phase 1 + 2B-1 verified; `_check_hard_constraints:330` | Medium |
| 8 | **Explanations partially evidence-grounded**: local explanations are templated from matched categories (supportable); external analyst explanations cite `review_id`s whose *existence* is validated but whose *claims* are not verified against snippet text | Crew2 exact-once checks (`:1086,:1092`) validate IDs, not truth | Medium |
| 9 | **Duplicate editions** (Sky Pride ×2) — mitigated by Phase 2B-1 work dedupe, uncommitted on this tree | `work_dedupe.py`; PHASE2B1 report | Was high; now mitigated in working tree |
| 10 | **Morphology exclusion bypass** ("cultivating" ≠ "cultivation") — **fixed in Phase 2B-1** word-form families | `recommendation_scoring.py:87` area; 2B-1 tests | Was high; fixed in working tree |

### 2.2 Direct answers to the twelve mandated questions

1. **Why relevant novels are not discovered?** Primarily #1/#2/#5 above:
   the local pool is empty of usable records, structured filters match
   nothing (no genres linked), and external discovery is gated/thresholded
   behind local-pool conditions and evidence gates. A conversational LLM
   with parametric knowledge *memorized* thousands of novels; NovelNexus
   can only return what it has fetched and indexed — today, almost nothing.
2. **Why unsuitable novels enter results?** Semantic floor permissiveness
   (#3), historically the morphology bypass and duplicate-edition twin
   passing exclusions (now fixed in working tree), and low-confidence
   external candidates passing relevance thresholds when local pool is
   empty (evidence gate mitigates the worst cases `[CODE]`).
3. **Why generic/repetitive?** n=2 works (#1) + no novelty/history (#4) +
   embedding bias toward generic "fantasy/progression" vocabulary in short
   docs. Repetition is mathematically unavoidable at current catalog size.
4. **Is metadata scarcity a bigger problem than ranking? Yes — `[VERIFIED]`.**
   Perfect ranking over 2 works still returns ≤2 works. Phase 2A's
   suspected-cause table ruled scoring weights out as primary cause.
5. **Does CrewAI justify its latency/cost? No evidence that it does.**
   `[VERIFIED]` No live agentic benchmark exists (all prior phases forbade
   credit calls); the path costs ≥4 LLM/agent turns plus tool loops
   (Discovery Researcher may call search tools repeatedly; Tavily budget
   ~6 searches + 8 extracts per request). Structured-output fragility is
   documented upstream for this CrewAI generation (markdown-fenced JSON
   breaking pydantic validation — crewAIInc/crewAI #3821, #3480; guardrail
   retry incompatibility #4126, #5544 `[EXTERNAL]`). Our exact-once
   validators catch failures but each failure burns inference quota before
   falling back. Quality gain over the deterministic pipeline is
   **unmeasured**, so the burden of proof is unmet →
   remove from hot path (Part 3).
6. **Duplicated work / lost context between stages?** `[CODE]` Yes,
   structurally: Preference Analyst output is consumed as text by later
   agents; Discovery Researcher re-derives queries (duplicating catalog
   search terms the deterministic layer already built); Evaluation Analyst
   re-reads serialized candidate summaries rather than raw evidence;
   Tavily search and Open Library search can fetch overlapping candidates
   that dedupe must merge downstream. Context survives via prompt strings,
   not typed state — lossy by construction.
7. **Semantic similarity mistaken for relevance? Yes (#3).** Query-as-
   document embedding + fixed cosine floor + 0.7 semantic weight means
   topical vocabulary overlap dominates constraint/preference fit.
8. **Are explanations evidence-supported? Partially.** Local: templated
   from actual matched categories — supported. External: analyst cites
   review/snippet IDs; existence is checked, semantic support is not.
   A snippet about "great worldbuilding" can be cited for a pacing claim
   undetected. `[CODE]`
9. **Hard vs soft constraints?** Hard: avoided-content (saved + query) →
   reject, now with word-form families and negation handling (verified).
   Soft: category/genre/theme keyword matches with weights — coarse but
   functional. Missing: graded constraints (e.g. "prefer male lead but
   accept ensemble"), which the seed data's `ensemble` gender value hints
   at needing.
10. **Does feedback change future results? No.** `[VERIFIED]` No feedback
    capture (like/dislike/pick), no history table, library ratings unused
    by scorers. The only personalization inputs are the static profile
    form and per-query text.
11. **Metadata quality vs ranking (overall)?** Metadata/catalog size is
    the binding constraint today; ranking defects were real but secondary
    and largely addressed in Phases 1/2B-1.
12. **Why did conversational AI feel better?** Parametric memory of
    thousands of titles + fluent per-title reasoning + no retrieval gates.
    NovelNexus cannot match that breadth until its catalog/external
    evidence grows — but it *can* beat it on constraint fidelity,
    provenance, and honesty (empty results instead of hallucinated filler),
    which the current design increasingly does.

### 2.3 Benchmark plan (practical, no fabricated results)

Current state: 50 prompts defined; gold labels cover only 2 works →
Precision@5/nDCG@5 **not computable** `[VERIFIED]`.

**Phase A — gold v2 (after Phase 2C import approval + machine-readable
import):** pool candidates per prompt (union of top-20 from deterministic,
semantic, external paths over the ~46-record catalog), two independent
annotators grade 0–3 (irrelevant / marginal / relevant / ideal) with a
written rubric per prompt category, adjudicate disagreements, freeze
`RECOMMENDATION_BENCHMARK_PHASE2.json` gold v2 with grades for every pooled
title. Effort: ~20 prompts × ~15 pooled titles × 2 raters ≈ 4–8 hours.

**Metrics (definitions to implement in the benchmark runner):**

| Metric | Definition | Target signal |
|---|---|---|
| Precision@5 | graded≥2 in top5 / 5, averaged | quality |
| nDCG@5 | DCG with grades 0–3, ideal-DCG from gold | ranking quality |
| Constraint violation rate | returned items containing a hard-excluded term / returned | must be 0 |
| Duplicate rate | duplicate works (post-dedupe key) in top5 / 5 | must be 0 |
| Catalog coverage | distinct works ever returned in benchmark / catalog size | breadth |
| Diversity | unique works + mean pairwise title/author distinctness per list | anti-repetition |
| Latency | p50/p95 wall time per mode (from request-id stage logs) | UX budget |
| LLM requests | provider calls per recommendation (counter in provider wrapper) | free-quota budget |
| Failure rate | empty-result or error responses / total | reliability |

**Runner:** offline-first (mocked LLM/Tavily like current tests) for CI;
optional live mode behind explicit flag + budget cap for provider bake-offs
(never in CI, never on free tiers without counting quota).

---

## Part 3 — Architecture alternatives (A/B/C) and recommendation

| Dimension | A. Current CrewAI (4 agents, 2 crews) | B. Lightweight hybrid | C. Hybrid + gated agentic research |
|---|---|---|---|
| Quality (evidence) | **Unmeasured** live; exact-once validation + fallbacks bound worst cases `[CODE]` | Deterministic+semantic measured offline, 434 tests; quality capped by catalog/metadata today | B's measured core + research only when catalog can't satisfy |
| Latency | 4+ sequential LLM turns + tool loops; Tavily extracts; minutes-class worst case `[CODE]` | DB/FTS/vector queries + ≤1 optional LLM call; sub-second to seconds | B latency normally; research path async (job), results cached |
| Inference requests / rec | ≥4 agent calls + tool-model retries + Tavily (search+extract) | 0–1 (parse or rerank/explain only) | 0–1 synchronous; research budgeted async |
| Infra needs | LiteLLM + providers + Tavily key; tool-capable models only | Postgres+pgvector only; LLM optional | B + worker + job queue |
| Complexity | 1,617-line agent service + prompts + crew plumbing | Fewer moving parts; rules + SQL | B complexity + job lifecycle |
| Reliability | Structured-output fragility upstream `[EXTERNAL]`; every failure → fallback (wasted quota) | Failure = deterministic path still returns; LLM down = degraded, not down | Same as B synchronously; research failures invisible to user |
| $0 cost fit | Poor: 50/day OpenRouter-free quota burns in ~10 recs | **Best:** works with zero LLM calls | Good: async budget can be capped daily |

**Decision: Option C-lite = B core, C on a short leash.** Synchronous path
is always B (deterministic parse → hybrid retrieval → hard filters →
deterministic rank → optional single rerank/explain call). External/agentic
research (Tavily search+extract, adapter fetches, candidate enrichment)
runs **asynchronously in the worker** when (a) local results < requested
count after constraints, or (b) user explicitly asks "search the web".
CrewAI is retired from the request path; if retained at all, only as an
offline enrichment experiment behind a flag. Rationale: Part 2 showed the
binding constraint is candidates/metadata, not multi-agent deliberation;
B/C-lite spends the scarce free inference budget where measurement can
prove value (rerank/explain), and keeps the system functional with **zero**
LLM availability.

Pipeline `[PROPOSAL]`:
`Query understanding (deterministic parse; optional 1 LLM parse call)
→ Candidate retrieval (PG FTS + pgvector + structured filters ∥ OpenLibrary
live ∥ cached research) → Work dedupe → Hard-constraint filter →
Evidence validation → Hybrid deterministic ranking → Selective LLM rerank
(top-N only, budget-gated) → Explanation generation (templated from
evidence; LLM-polished only with citation check) → Feedback capture`.

---

## Part 4 — Database migration (MySQL → Supabase PostgreSQL + pgvector)

### 4.1 Schema mapping

| MySQL today | PostgreSQL target | Notes |
|---|---|---|
| `books` (title, author, description, source, external_id, cover_url, tone, pacing, length_category, status legacy) | `books` same + `canonical_title`, `alternative_titles text[]`, `original_language`, `publication_status`, `platform`, `metadata_url`, `verification_status`, `confidence`, `source_name/source_id` (from Phase 2C seed), `embedding vector(384)`, `embedding_model`, `embedding_version`, `search_text` (tsvector generated) | Seed fields finally land |
| `genres/themes/tags` + join tables | Same shape (keep compatibility) or `text[]`/normalized — keep normalized to limit churn | 5 genre rows exist, 0 links |
| `users` (password_hash, google_sub?) | Same; **keep Argon2id hashes** (pwdlib hashes are dialect-agnostic) | No password reset needed `[CODE]` |
| `user_profiles` (JSON preferences) | Same + typed columns later | JSON works in PG natively |
| `user_library_entries` | Same | Ratings finally usable as features |
| — (nothing) | `recommendation_events`, `feedback` (like/dislike/pick + context), `embedding_jobs`/job table, `provider_usage` counters | New tables, additive |
| Chroma `novelnexus_books` | `books.embedding` + pgvector | Derived data; rebuildable |

### 4.2 Risks and compatibility

- `[VERIFIED]` Alembic baseline is MySQL-flavored; PG migration needs new
  baseline (or `alembic` autogenerate against PG after `create_all`
  parity) — do not attempt in-place dialect conversion of old migrations.
- Data volume is trivial (3 books, 13 users) — migration risk today is
  near-zero; the expensive mistake would be migrating *after* the catalog
  grows without a script. Migrate now, while empty. `[RISK]`
- pgvector: Supabase ships pgvector preconfigured `[EXTERNAL]`; `vector`
  supports ≤2,000 dims indexed (384-dim bge-small fits easily)
  `[EXTERNAL]`. At NovelNexus scale (<10K books for years) **exact
  sequential scan beats any ANN index** — start with **no vector index**,
  add HNSW (`vector_cosine_ops`) only when measured p95 query time demands
  it; IVFFlat is the wrong tool here (needs data volume to train lists)
  `[EXTERNAL]`.
- Full-text: PG `tsvector`/`ts_rank` + `websearch_to_tsquery` replaces
  today's MySQL `LIKE` search — a capability *upgrade*, available day one.
  Hybrid: FTS rank + cosine + structured filter in one SQL statement,
  finally fixing Phase 1 B2 (semantic-only retrieval).
- Embedding versioning: store `embedding_model` + `embedding_version` per
  row; re-embed via worker job; never mix dims in one column version
  (use new column per model generation during transition).
- Google OAuth: provider-agnostic (own JWT minting) — unaffected by DB
  move; only the users table location changes. `[CODE]`
- Backup/rollback: Supabase free has **no automatic backups/PITR**
  `[EXTERNAL]` — mitigation: scheduled `pg_dump` to the VM/object storage
  via worker/cron + keep MySQL untouched until PG benchmark passes
  (dual-run read comparison), rollback = flip `DATABASE_URL` back.

### 4.3 Supabase replaces MySQL + Chroma? **Yes.** `[PROPOSAL, grounded]`

One PG instance holds relational data + vectors + FTS + job queue
(`SELECT … FOR UPDATE SKIP LOCKED`). Chroma adds an operational system
(volume, sync drift, separate backup) for zero benefit at this scale.
Supabase free limits (500MB DB, pause-after-1-week, 5GB egress)
`[EXTERNAL]` are sufficient for the pilot catalog (46 books ≈ KBs; even
10K books with 384-dim vectors ≈ tens of MB).

### 4.4 Proof-of-concept design (no migration performed by this audit)

1. Stand up throwaway Supabase project (human action, future phase).
2. Apply PG schema (§4.1 subset: books+metadata+embedding+FTS).
3. Load the **same** data both sides: live 3 books + Phase 2C 46 verified
   records (embeddings computed with existing FastEmbed/bge-small-384).
4. Run identical query set (benchmark `baseline_subset_20`): Chroma path
   vs PG path (FTS-only, vector-only, hybrid) capturing top-k overlap,
   constraint violations, latency p50/p95 (local loop, 20 runs each).
5. Acceptance: hybrid ≥ Chroma top-5 overlap quality on labeled prompts
   (gold v2 §2.3), violations = 0 both sides post-2B-1 rules, PG p95 ≤
   Chroma p95 + 20%. Fail → keep Chroma, revisit.
6. Decision gate before any production cutover.

---

## Part 5 — LLM providers (researched 2026-12-10, official docs)

| | OpenRouter free | Gemini free tier | Groq free | Ollama (local, existing) |
|---|---|---|---|---|
| Access | `:free` model variants / `openrouter/free` router `[EXTERNAL]` | Selected Flash models free of charge; limits shown per-project in AI Studio `[EXTERNAL]` | Free plan models incl. `openai/gpt-oss-120b/20b`, `qwen/qwen3.8-27b` (preview) `[EXTERNAL]` | Self-hosted `llama3.2` default (`.env.example:46`) |
| Rate limits | **20/min, 50/day** per account (all keys) unless ≥$10 credits ever purchased → 1,000/day; negative balance blocks free models `[EXTERNAL]` | RPM/TPM/RPD per project, not publicly tabulated for most models; free-tier inputs **may be used to improve Google products** `[EXTERNAL]` | Org-level: 30 RPM, **1,000 RPD, 8K TPM, 200K TPD** for gpt-oss models `[EXTERNAL]` | Local CPU-bound; no quota, slow on shared VM |
| Structured JSON | Model-dependent; router filters for structured-output support `[EXTERNAL]` | Strong native JSON mode on Flash models `[EXTERNAL]` | gpt-oss tool/JSON reliability varies (code already notes quirks, `llm_provider.py:17`) `[CODE]` | Weakest; tool-calling spotty `[CODE]` |
| Context | Varies by model (catalog API) | Large (1M-class on Flash) `[EXTERNAL]` | 131K on gpt-oss `[EXTERNAL]` | Model/local RAM bound |
| $0 production fit | **Pilot-only**: 50/day ≈ 10–50 recs/day at 1–4 calls/rec; fine as fallback | Viable but data-use caveat conflicts with user-query privacy posture; limits opaque | **Best free headroom today**; model churn is real (Llama free removals Aug 2026) `[EXTERNAL]` — pin via config, expect swaps | Dev/test only; cannot run usefully on 2-OCPU ARM VM alongside API |

**Findings:** (a) No free tier is "permanent" — Groq removed Llama chat
models from free in Aug 2026 `[EXTERNAL]`; config must treat model IDs as
swappable data, not code. (b) OpenRouter's 50/day is the binding constraint
for the proposed CrewAI design (Option A) and merely tight for B/C-lite
(≤1 call/rec → ~50 recs/day ceiling without credit purchase). (c) Gemini's
free-tier data-use terms require an explicit privacy decision before
sending user queries. (d) All three remote providers expose OpenAI-compatible
chat endpoints (Groq/OpenRouter natively; Gemini via its OpenAI-compat
layer) — one HTTP client can serve all. `[EXTERNAL]`

**Provider abstraction `[PROPOSAL]`** (extends existing
`backend/services/llm_provider.py` pattern):

```
LLMProvider (protocol): complete_json(task, schema, messages, budget) -> parsed | ProviderUnavailable
  ├─ OpenAICompatProvider(base_url, api_key, model_per_task)   # Groq / OpenRouter / Gemini-compat / Ollama /v1
  ├─ Task budgets: parse=1 call, rerank=1 (top≤10), explain=1 (optional), research=async-only
  ├─ Fallback chain per task (config list), circuit breaker → deterministic-only mode
  └─ Usage counters → provider_usage table (alert at 80% daily quota)
```

Structured output strategy: request JSON mode/`response_format` where the
model supports it; always `model_validate` locally; retry **once** with a
repair prompt; on second failure degrade (rules-only parse / templated
explanation) — never fail the request. The system must remain fully
functional with all remote LLMs down: deterministic parse (Phase 1 regex +
category lexicon), PG hybrid retrieval, deterministic ranking, templated
explanations. That property already exists in fallback form `[VERIFIED]`
and becomes the primary path.

---

## Part 6 — Unsloth assessment

`[EXTERNAL]` Unsloth fine-tunes LLMs (LoRA/QLoRA) on a single GPU;
minimum VRAM ≈6 GB for 8B QLoRA; docs guidance: <300 rows → instruct model
SFT, 300–1,000 high-quality rows viable, 1,000+ rows for base-model SFT.

**Assessment for NovelNexus: NOT in the initial architecture.**
`[PROPOSAL]` Reasons: (1) NovelNexus has **zero** labeled preference/
feedback data today (no feedback capture exists — §1.8), so there is
nothing to train a personalization/reranker on except synthetic data,
which would mostly teach the model to imitate the teacher that generated
it. (2) Query understanding is currently deterministic rules with verified
tests; an LLM-parse call (Part 5) covers nuance without a training
pipeline. (3) Training requires a GPU host (local Windows dev box or
Colab/Kaggle free — not the Oracle ARM VM), plus serving infra for the
resulting model; that is real operational weight for unproven gain.
(4) The embedding/rerank gap, if it appears, is better addressed first with
off-the-shelf models (current FastEmbed bge-small; candidate upgrades:
bge-base, or a cross-encoder reranker) whose quality is measurable offline
via gold v2.

**Revisit criteria (all must hold):** ≥1,000 human-labeled
query→preference or candidate-grade examples from real usage; gold-v2
benchmark showing LLM/rerank errors that fine-tuning plausibly fixes;
GPU budget (free Colab/Kaggle acceptable for experiments). Until then,
Unsloth = later optimization experiment, not architecture.

---

## Part 7 — Production frontend (Next.js + TypeScript) `[PROPOSAL]`

Current Streamlit surface to replace (§1.2): Home, Discover (catalog
search + natural-language "hybrid" search), Your Recommendations
(natural-language search with mode labeling), My Library (status/rating
updates), Profile (genre prefs, avoided content, tone/pacing/length),
Login/Register + Google OAuth, book detail/metadata editing + Royal Road
import (admin-ish actions in Discover).

**App Router structure:**

```
frontend-next/
  app/
    (auth)/login/page.tsx, register/page.tsx, auth/callback/route.ts
    (app)/page.tsx                  # Home: hero search + genre browse
    (app)/discover/page.tsx         # catalog browse + NL search (mode badge)
    (app)/recommendations/page.tsx  # NL search results + evidence + feedback
    (app)/library/page.tsx          # status/rating editor
    (app)/profile/page.tsx          # preferences form
    (app)/books/[id]/page.tsx       # detail: evidence, provenance, library actions
    api/[...backend]/route.ts       # optional BFF proxy (mind 120s Vercel limit)
  components/ (BookCard, EvidenceList, ModeBadge, FeedbackButtons, Skeleton…)
  lib/ (api client w/ cookie session, types from OpenAPI, auth guard)
  middleware.ts                     # protected-route redirect for (app)/*
```

- **Auth:** backend remains issuer (own JWT + Google Code Flow). Browser
  stores only an `httpOnly` session cookie set by a backend/BFF endpoint
  (replacing today's sid-store hack); `middleware.ts` gates `(app)/*`.
  Never tokens in `localStorage` for the public deployment. `[PROPOSAL]`
- **API integration:** typed client generated/hand-synced from FastAPI
  OpenAPI; browser calls Vercel-hosted `/api/*` proxy **or** cross-origin
  to the Oracle backend with CORS allowlist (decision in Part 8 — proxy is
  simpler for cookies but inherits the 120s timeout; B/C-lite recs should
  complete in seconds, research is async).
- **Streaming/UX:** recommendations endpoint returns fast local/hybrid
  results first; async research completions arrive via polling/SSE refresh
  ("3 more found from the web") — never block the page on Tavily/LLM.
- **SEO:** SSR/SSG for Home + public book pages (`/books/[id]`) with
  metadata from catalog fields; authenticated surfaces `noindex`.
- **Responsive:** mobile-first card lists; NL search box is the primary
  mobile affordance; avoid Streamlit's desktop-sidebar assumptions.

Migration note: `frontend/pages/*.py` stubs signal the intended page
split already; the Next.js routes above mirror them almost 1:1.

---

## Part 8 — Free deployment feasibility

| Component | Verdict | Key constraints `[EXTERNAL]` |
|---|---|---|
| **Vercel Hobby** (Next.js) | ✅ Pilot-grade | Non-commercial personal use only (commercial → Pro $20/mo); function max 300s but **proxied external timeout 120s**; 100GB transfer; exceeding quotas pauses features until reset. Keep recommendation calls <120s (async research design) or call backend direct from browser. |
| **Oracle Always-Free VM** (FastAPI + worker) | ⚠️ Feasible, fragile | A1 allowance now **2 OCPU / 12 GB** (halved Jun 2026; docs conflict for paid tenancies), home-region only, frequent "out of host capacity"; idle reclaim if <20% CPU/network/memory p95 over 7 days `[EXTERNAL]`. ARM64: python:3.13-slim + all current deps ship arm64 wheels (crewai/chromadb/fastembed/fastapi) — **drop Chroma** (also removes the heaviest ARM risk). FastEmbed CPU inference on 2 OCPU is OK for 384-dim bge-small at pilot scale; batch embeddings in worker, not request path. |
| **Supabase Free** (PG+pgvector) | ✅ Pilot-grade | 500MB DB/project, 2 active projects, **pause after 1 week inactivity**, 5GB egress, no auto-backups `[EXTERNAL]`. Keep-alive = regular API traffic (real usage usually suffices; a daily health query from the worker is belt-and-braces, not a guarantee). pg_dump cron to VM disk. |
| **OpenRouter free** LLM | ⚠️ Fallback only | 50 req/day ceiling (Part 5). Fine as fallback; **not** primary. |
| **Groq free** LLM | ✅ Primary free | 1K req/day / 200K tokens/day org-wide `[EXTERNAL]`; at ≤2 calls/rec ≈ 100–500 recs/day depending on prompt size. Monitor via usage counters. |
| **Embeddings** | ✅ | FastEmbed bge-small (existing, 384-dim) on VM/worker; cache model in Docker layer/volume. |
| **Background jobs** | ✅ PG queue | Same VM, separate container/process; `jobs` table + `FOR UPDATE SKIP LOCKED`; retries = attempts counter + exponential backoff + dead-letter state; no Redis/Celery needed at this scale. FastAPI + worker share the 2 OCPU — worker concurrency 1, niceness/low priority. |
| **GitHub Actions CI/CD** | ✅ | Free minutes sufficient. Pipeline `[PROPOSAL]`: PR → pytest (SQLite) + ruff → build arm64 image → push GHCR → SSH deploy (docker compose pull/up, healthcheck) → frontend via Vercel Git integration. Rollback = redeploy previous image digest (keep last-known-good tag); DB migrations must be backward-compatible or gated by expand/contract. |

**Overall:** genuinely $0 for a public pilot with the constraints above
honored. The first thing that breaks with success is inference quota
(Groq tokens/day), then Vercel Hobby commercial-use terms — both are
business-plan triggers, not engineering failures.

---

## Part 9 — External integrations audit

Classification key: 1 Implemented+verified · 2 Implemented, unverified live ·
3 Partial · 4 Blocked by external restrictions · 5 Not implemented ·
6 Not worth integrating.

| Source | Class | Evidence |
|---|---|---|
| Open Library | **1** | Public API client `backend/services/external_book_source.py` (search, dedupe, graceful degradation); Phase 2C fetched 69 candidates live; unit-tested with mocked HTTP. Canonical source for seed + live fallback. |
| Google Books | **3** | No backend adapter. Frontend-only cover lookup (`app.py:193`); no metadata ingestion search path. Cheap to add later as another `ExternalCandidate` provider (API surface is simple), priority below Open Library. |
| Tavily | **2** | Search+extract implemented with budgets/caches (`web_discovery_service.py:233-484`); 18 mocked tests pass `[VERIFIED]`; **no live call made in any audit phase** (credit discipline) — live quality/latency unverified. Free tier 1,000 credits/mo (`.env.example:62`). Keep async-only (Part 3). |
| Exa | **5 (removed)** | Fully removed in earlier phase; grep-verified zero Exa code remains. Do not re-add (Tavily covers the role). |
| Royal Road | **2/4** | Single-book importer + evidence service + site adapter implemented `[CODE]`; live fetch returned **HTTP 403 anti-bot** in Phase 2C probes (not bypassed). Adapter tests pass with fixtures. Usable only when/if fetches succeed from deployed egress IP — treat as opportunistic, never load-bearing. |
| Scribble Hub | **4** | Adapter exists (`site_adapters.py:106`); live probe HTTP 403 Cloudflare `[VERIFIED Phase 2C]`. Blocked; do not bypass. |
| Wattpad | **3** | Adapter exists (`:175`) but notes JS-required pages limit extraction; no live verification. Low priority. |
| Fantasy Book Review | **3** | Adapter exists (`:241`), review-snippet extraction; no live verification recorded. Niche value (reviews as evidence). |
| Reddit | **6** | Adapter stub deliberately disabled (`is_available()→False`, `:317-323`); domain also in web-fetch blocklist. Correct call — terms require OAuth; not worth it. |
| Goodreads | **6** | Domain blocklisted in web discovery (`_BLOCKED_DOMAINS`, `web_discovery_service.py:86`); Phase 2C probe returned bot-variant page. Correctly excluded. |

**Prioritization `[PROPOSAL]`:** (1) Open Library — primary live external +
seed foundation. (2) Tavily — async research only, budget-capped, once the
worker exists. (3) Google Books — optional cheap metadata enrichment.
(4) Royal Road — opportunistic single-book import when fetchable.
Everything else: freeze or remove.

---

## Part 10 — Security and environment findings

### 10.1 `.env` hash discrepancy (metadata/hash only)

`[VERIFIED]` (method: file metadata + SHA-256 + git tracking checks only;
contents/values were never read or printed in any phase):

- `.env`: 1,675 bytes, created 2026-11-04, **last modified 2026-12-09
  17:03:36**. SHA-256 stable across repeated reads on 2026-12-10:
  `0531C1D317690C215622998A6FB3481D94767885BD0FACD1E1EADAD556525847`.
- The earlier recorded hash (`313BAB4C…`, docs-work phase) predates the
  Dec 9 write. `.env.example` was also modified 2026-12-09 18:10 — same
  evening, consistent with a deliberate configuration edit between phases
  (grep of `.env.example` shows current free-model defaults including
  `AI_GROQ_MODEL=openai/gpt-oss-120b`, `:50`).
- `.env` is untracked + gitignored (`.gitignore:14`); `git ls-files` shows
  only `.env.example` tracked; no `.env` history in git. No code in the
  repo writes `.env` (grep: no `set_key`/write-mode opens). `[VERIFIED]`
- **Conclusion:** discrepancy explained by an out-of-band Dec 9 edit, not
  by Phase 2C (2026-12-10) or any audited code path. **No evidence of
  compromise.** Which keys changed cannot be determined without reading
  contents, which remains prohibited; a local owner-side diff is the only
  content-level check. Recommendation: rotate any key that was pasted into
  chat/logs during Dec 9 work — precautionary, not an incident claim.

### 10.2 Application security findings

| Area | Finding | Severity |
|---|---|---|
| Password hashing | Argon2id via pwdlib `recommended()` `[CODE]` | OK |
| JWT | HS256, integer sub, server-side secrets via settings `[CODE]` | OK (ensure prod secret ≠ dev default — unverifiable here) |
| Google OAuth | Single-use in-memory state; error-code-only logging; no auto-link of password accounts `[CODE]` | OK; in-memory = single-instance OK, must move to DB before multi-replica |
| CORS | **Absent** — required before Next.js browser-direct calls; add allowlist for Vercel domain only `[VERIFIED absence]` | Medium (blocks Part 7 browser-direct option) |
| Rate limits | In-memory per-user (20/60s rec search) `[VERIFIED]`; resets on restart, per-process | Low at pilot scale |
| Logging | Strong redaction filter (tokens/emails/DB creds) `[VERIFIED]`; rotating files 5×5MB | OK |
| Docker | Runs as **root** (no `USER`), `.env` via compose `env_file` (not baked — `.dockerignore` verified) `[VERIFIED]` | Medium: add non-root user + read-only FS in deployment phase |
| Secrets in git | Only `.env.example` tracked; `data/` gitignored (Phase 2C files present on disk, uncommitted) `[VERIFIED]` | OK |
| Rate-limit/auth abuse surface | No account lockout/CAPTCHA; registration open | Low for pilot; revisit at public launch |

No secret *values* are included in this report.

---

## Part 11 — Final architecture decision

### 11.1 Decision summary

**Adopt: deterministic-first hybrid (B) with gated async research (C-lite),
Supabase PG+pgvector replacing MySQL+Chroma, Groq-free/OpenRouter-fallback
LLM abstraction, Next.js on Vercel Hobby, FastAPI+worker on Oracle ARM,
GitHub Actions CI/CD.** CrewAI crews retire from the request path.
Streamlit retires after Next.js parity. Unsloth deferred indefinitely
pending data.

### 11.2 Keep / replace / simplify / optional / remove

| Action | Item | Why |
|---|---|---|
| **Keep** | FastAPI routers/contracts, auth+Google Code Flow, profile/library models, Phase 1 query parsing, Phase 2B-1 dedupe/morphology, grader-side exact-once validation habits, redacted logging, Open Library client, Tavily budgeted client, test suite (434) | Verified working; redesign risk concentrated where evidence is weakest |
| **Replace** | MySQL → Supabase PG; Chroma → pgvector column; LIKE search → PG FTS; synchronous CrewAI → pipeline + worker research; Streamlit → Next.js; in-memory OAuth state/sessions → DB-backed | Removes two operational systems, fixes B2 retrieval gap, cuts inference spend |
| **Simplify** | Ranking: one hybrid scorer (FTS+vector+structured) instead of 3 mode-specific scorers; providers: one OpenAI-compat client instead of LiteLLM-crew coupling; jobs: PG queue, no Redis | Fewer paths = fewer divergence bugs (Phase 1 fixes had to be applied 3×) |
| **Optional** | LLM rerank (1 call, budget-gated), LLM explain polish (citation-checked), Tavily research (async), Google Books enrichment, Gemini provider | Each must earn its quota via gold-v2 metrics |
| **Remove** | CrewAI from request path, RFantasy/Goodreads/Wattpad adapter maintenance, empty `frontend/pages/*.py` stubs, legacy `POST /auth/google` ID-token route (after migration window), Chroma dependency | Dead weight and quota risk |

### 11.3 System diagram

```mermaid
flowchart LR
  subgraph Client["Browser"]
    NX["Next.js app<br/>(Vercel Hobby)"]
  end
  subgraph VM["Oracle Always-Free ARM VM (2 OCPU / 12 GB)"]
    API["FastAPI backend<br/>(Docker)"]
    WK["Python worker<br/>(Docker, concurrency 1)"]
    EMB["FastEmbed bge-small<br/>(in worker)"]
  end
  SB[("Supabase PostgreSQL<br/>+ pgvector + FTS<br/>+ job queue")]
  OL["Open Library API"]
  TV["Tavily API<br/>(async research only)"]
  LLM["Groq free (primary)<br/>OpenRouter :free (fallback)<br/>Ollama (dev only)"]
  NX -->|"cookie session, &lt;120s sync calls"| API
  API --> SB
  WK --> SB
  WK --> EMB
  API -.->|"live fallback search"| OL
  WK -.->|"budgeted"| TV
  WK -.-> OL
  API -->|"≤1 call: parse/rerank/explain"| LLM
  WK -->|"enrichment jobs"| LLM
```

### 11.4 Recommendation pipeline

```mermaid
flowchart TD
  Q["User query + saved profile"] --> P["Deterministic parse<br/>(Phase 1 rules)"]
  P -->|"optional, budget-gated"| LP["LLM parse<br/>(1 call, JSON schema)"]
  LP --> M["Merged preferences<br/>hard avoids + soft prefs"]
  P --> M
  M --> R["Hybrid retrieval<br/>PG FTS ∥ pgvector ∥ structured filters<br/>+ live Open Library"]
  R --> D["Work dedupe (2B-1) → hard-constraint filter<br/>(word-forms, negation)"]
  D --> V["Evidence validation<br/>(drop no-evidence externals)"]
  V --> S["Deterministic hybrid ranking<br/>(FTS + cosine + profile match)"]
  S -->|"needs more / user asked web"| J["Async research job<br/>(worker: Tavily/adapters → enrich → cache)"]
  S --> RR{"Rerank budget left?"}
  RR -->|"yes, top≤10"| LR["LLM rerank<br/>(1 call)"]
  RR -->|"no / LLM down"| T["Templated explanations<br/>from matched evidence"]
  LR --> T
  T --> OUT["Results + mode/source badges"]
  OUT --> F["Feedback capture<br/>(pick / like / dislike / save)"]
  F --> SB2[("recommendation_events<br/>+ feedback tables")]
```

### 11.5 Deployment architecture & CI/CD `[PROPOSAL]`

```mermaid
flowchart LR
  GH["GitHub repo"] -->|"PR"| CI["GitHub Actions<br/>pytest + ruff<br/>build arm64 image → GHCR"]
  CI -->|"SSH deploy"| VM["Oracle VM<br/>docker compose pull/up<br/>healthcheck + rollback<br/>to previous digest"]
  GH -->|"Git integration"| VC["Vercel Hobby<br/>Next.js"]
  VM -.->|"pg_dump cron"| BK["VM disk backups<br/>(+ off-VM copy later)"]
```

Folder structure (target, additive migrations only):
`backend/` (keep; swap `core/database.py` URL, add `services/retrieval.py`,
`services/jobs.py`, retire `agentic_discovery_service.py` to
`experiments/`), `database/models/` (+`events.py`, `feedback.py`,
`jobs.py`), `alembic/` (new PG baseline), `worker/` (entrypoint reusing
backend services), `frontend-next/` (Part 7), `data/` (seed, pending
gitignore decision), `reports/` (this series), `.github/workflows/`.

API changes (additive): `POST /recommendations/search` unchanged contract;
add `POST /feedback`, `GET /recommendations/{id}/status` (async research
completion), `GET /healthz` (exists via compose healthcheck — formalize).

---

## Part 12 — Implementation roadmap (dependency-aware)

Effort in focused engineer-days (AI-assisted, this codebase). **Recommendation
quality before frontend migration**, per instructions.

### Phase 0 — Decisions & safety gates (0.5 d)
- **Deliverables:** approve this audit's §11 decisions; decide `data/`
  gitignore handling; decide Gemini privacy posture; confirm Groq account
  quotas in console (owner action, no values shared).
- **Files:** none (process). **Deps:** none. **Risks:** none.
  **Validation:** written approvals. **Rollback:** n/a.

### Phase 1 — Catalog import to *current* MySQL + gold v2 (2–3 d)
- **Objective:** measurable quality baseline exists before any redesign.
- **Deliverables:** idempotent import script for the 46 verified Phase 2C
  records (pre-check title+author across sources; `(source,external_id)`
  idempotency; tag encoding for verified gender/power per §11 mapping
  decision); human gold labeling (§2.3 Phase A) over expanded catalog;
  benchmark runner implementing §2.3 metrics offline.
- **Files:** `scripts/import_catalog_seed.py` (new), `tests/test_benchmark_runner.py`,
  `RECOMMENDATION_BENCHMARK_PHASE2.json` (gold v2), `backend/services/book_service.py` (pre-check only if needed).
- **Deps:** Phase 0. **Risks:** Mistborn bundle + author-reduction judgments
  (flagged in 2C report); labeler disagreement.
  **Validation:** import counts = 46 new distinct works; dedupe report
  zero collisions; benchmark produces Precision@5/nDCG@5/violations.
  **Rollback:** delete imported rows by `source='openlibrary'` batch tag
  (script prints affected ids first; dry-run default).

### Phase 2 — Simplify request path: pipeline behind flag (3–5 d)
- **Objective:** B-core synchronous path (FTS-on-MySQL interim via LIKE++
  or defer FTS to Phase 3 PG; vector via existing Chroma interim) with
  CrewAI demoted behind `AGENTIC_DISCOVERY_ENABLED=false` default.
- **Deliverables:** unified `retrieval/hybrid` service reusing Phase 1/2B-1
  components; provider abstraction (OpenAI-compat, task budgets, circuit
  breaker, usage counters); templated evidence explanations; requests
  complete with LLM fully disabled.
- **Files:** `backend/services/llm_provider.py` (extend),
  `backend/services/recommendation_pipeline.py` (new),
  `backend/services/semantic_recommendation_service.py` (delegate),
  `backend/core/config.py` (task model/budget settings).
- **Deps:** Phase 1 metrics. **Risks:** rank-order regressions vs baselines.
  **Validation:** full tests green; benchmark (mocked LLM) ≥ previous
  deterministic baseline on gold v2; LLM-off smoke test passes.
  **Rollback:** feature flag back to current modes (code retained).

### Phase 3 — Supabase PG + pgvector migration + PoC gate (3–4 d)
- **Objective:** §4.4 PoC → cutover if accepted.
- **Deliverables:** PG Alembic baseline, schema §4.1, dual-run comparison
  report (Chroma vs PG hybrid, same queries/data), cutover runbook,
  pg_dump cron; keep-alive job.
- **Files:** `alembic/versions/0005_pg_baseline.py` (new chain),
  `backend/core/database.py`, `backend/services/chroma_book_index.py`
  (retire after gate), models (+embedding columns/versioning).
- **Deps:** Phase 2 (pipeline must be DB-agnostic), owner-created Supabase
  project. **Risks:** Supabase free pause behavior; connection limits from
  VM (use transaction pooler). **Validation:** PoC acceptance §4.4-5.
  **Rollback:** `DATABASE_URL` flip back to MySQL (data dual-written or
  re-dumpable during transition window — decide in runbook).

### Phase 4 — Worker + async research + feedback (3–4 d)
- **Objective:** C-lite research leg + personalization data.
- **Deliverables:** PG job queue + worker container; research jobs
  (Tavily/OL/adapters, budget-capped, cached into `books` as
  `unverified`→promoted only via evidence rules); `feedback` +
  `recommendation_events` capture; history-aware rerank input (seen
  penalty) behind flag with benchmark A/B.
- **Files:** `worker/`, `database/models/jobs.py`+`feedback.py`,
  `backend/api/feedback.py` (new), pipeline hooks.
- **Deps:** Phase 3. **Risks:** Tavily credit burn (hard daily caps +
  kill switch). **Validation:** job retry/dead-letter tests; feedback
  round-trip test; benchmark constraint violations stay 0.
  **Rollback:** worker stop + flag off; research cache rows remain but
  unused.

### Phase 5 — Deployment hardening (2 d)
- **Objective:** $0 production pilot on Oracle + GH Actions.
- **Deliverables:** non-root Docker user, health/readiness endpoints,
  GH Actions CI/CD (§11.5), CORS allowlist config, DB-backed OAuth state/
  sessions, backup cron + restore test, quota dashboards (usage counters).
- **Files:** `Dockerfile`, `docker-compose.yml`, `backend/main.py` (CORS),
  `.github/workflows/*`, `backend/services/google_oauth_service.py` (store).
- **Deps:** Phase 3/4. **Risks:** Oracle capacity/idle-reclaim (§8);
  ARM wheel gaps (mitigate: drop Chroma/CrewAI deps shrinks surface).
  **Validation:** deploy from clean VM script; restore-from-backup drill.
  **Rollback:** previous image digest redeploy (runbook).

### Phase 6 — Next.js frontend (5–8 d)
- **Objective:** Part 7 parity, then Streamlit retirement.
- **Deliverables:** routes/components per Part 7; cookie auth; feedback
  buttons wired; evidence/provenance UI; loading/empty/error states;
  `frontend/pages/*.py` stubs deleted only at parity sign-off.
- **Files:** `frontend-next/` (new), deprecate `frontend/app.py`.
- **Deps:** Phase 5 (CORS + cookie session). Frontend must **not** precede
  Phase 1–4. **Risks:** 120s proxy timeout if misused as synchronous
  research channel (design prevents). **Validation:** parity checklist vs
  Streamlit features; Lighthouse/UX smoke on mobile viewport.
  **Rollback:** Streamlit service remains deployable until parity accepted.

### Phase 7 — Revisit triggers (no committed date)
- Unsloth fine-tune **iff** §6 criteria met; HF/IVFFlat index **iff**
  measured p95 demands; paid tiers **iff** free quotas bind user-visible
  quality (OpenRouter ≥$10 credits → 1,000/day is the cheapest first step;
  Vercel Pro if commercial use begins). Each trigger requires a fresh
  mini-audit with gold-v2 measurements.

**Explicit non-goals:** no schema changes beyond additive migrations in
Phases 1–6; no live-provider bake-off without budget caps; no
import of the 4 partial Phase 2C records until human-supplied synopses;
no `.gitignore` change without the Phase 0 decision.

---

## Appendix A — Evidence index

| Claim area | Source |
|---|---|
| 434 tests pass | This session, `pytest -q --basetemp=…` (255+179 tmp-permission run documented in header) |
| Live catalog 3 books / 0 linked genres / 13 users | Read-only SELECTs this session (counts only) |
| Phase 1/2A/2B-1 findings | `PRE_MIGRATION_VALIDATION.md`, `RECOMMENDATION_INTELLIGENCE_BASELINE.md`, `PHASE2B1_IMPLEMENTATION_REPORT.md` |
| Phase 2C dataset + source probes (RR 403, SH 403, NU, GR) | `reports/PHASE2C_CATALOG_AUDIT.md`, `data/catalog_seed_50.json` |
| OpenRouter/Gemini/Groq limits | Official docs retrieved 2026-12-10: openrouter.ai/docs/api_reference/limits, aistudio.google.com/docs/rate-limits + billing, console.groq.com/docs/rate-limits |
| Supabase free limits + pgvector | supabase.com/pricing + /docs/guides/platform/billing-on-supabase (retrieved 2026-12-10) |
| Oracle A1 halving + idle reclaim | docs.oracle.com Always Free Resources (current 1,500 OCPU-h/9,000 GB-h) + InfoQ 2026-07-03 report of June 2026 change |
| Vercel Hobby 120s proxy + non-commercial | vercel.com/docs/limits, /docs/plans/hobby, /docs/functions/limitations (retrieved 2026-12-10) |
| pgvector index guidance | github.com/pgvector/pgvector indexing docs (retrieved 2026-12-10) |
| CrewAI structured-output fragility | crewAIInc/crewAI issues #3821, #3480, #4126, #5544 `[EXTERNAL]` |
| Unsloth VRAM/dataset guidance | unsloth.ai/docs (requirements + fine-tuning guides, retrieved 2026-12-10) |
| `.env` discrepancy | Metadata + SHA-256 only (§10.1); contents never accessed |

## Appendix B — Unverified items (require future evidence)

1. Live LLM quality/latency of every provider for parse/rerank/explain
   tasks (needs capped live bake-off against gold v2).
2. Live Tavily search/extract quality and credit burn per research job.
3. Royal Road fetch success from Oracle egress IP (current evidence: 403
   from dev network).
4. Exact Gemini free-tier numeric limits per project (console-only).
5. Google OAuth live token-exchange success path error codes.
6. Oracle A1 provisioning success in the owner's home region (capacity).
7. Whether Supabase free project stays unpaused under pilot traffic +
   daily worker query (monitor during Phase 3).

---

*Phase 3 audit complete. No implementation was performed. Awaiting explicit
approval before Phase 0/1 of the roadmap.*
