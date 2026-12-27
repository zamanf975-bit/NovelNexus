# NovelNexus — Pre-Migration Validation

Date: 2026-12-09 · Status: **audit complete, implementation NOT approved**
Scope: read-only code trace + official-docs review. No application code, `.env`,
database, dependencies, cloud resources, or live external APIs were touched.

Status legend used below: **[CODE]** verified by reading current source ·
**[TEST]** verified by the existing mocked test suite (394 passed) ·
**[DOC]** per official vendor documentation · **[NOT TESTED]** no evidence yet,
must pass a PoC in §5 before it can be claimed working.

---

## 1. Task 1 — Execution-path trace (what actually happens to a query)

### 1.0 One endpoint, two UI pages

Both pages call the **same** endpoint; the page does not choose the workflow:

| UI page | Call site | Endpoint |
|---|---|---|
| Discover — "Find a novel by description" | `frontend/app.py:910` | `POST /recommendations/search` |
| Your Recommendations (four-agent) | `frontend/app.py:1297` | `POST /recommendations/search` |

`backend/api/recommendations.py:30-43` → `search_recommendations()`
(`backend/services/semantic_recommendation_service.py:181`). The **server-side
flags**, not the page, select the mode (`semantic_recommendation_service.py:191-241`):

1. `AGENTIC_DISCOVERY_ENABLED=true` → `search_with_agents()` (four-agent).
2. Agentic raises → falls through (see B3).
3. `SEMANTIC_RECOMMENDATIONS_ENABLED=true` → hybrid `rank_books()`.
4. Otherwise → deterministic profile ranking `get_recommendations()`.

The Discover catalog browse grid is separate: `GET /books/?genre=&q=`
(`backend/api/books.py:117-134`) — plain catalog filtering, no NL parsing.

### 1.1 Four-agent path (Your Recommendations, when agentic succeeds)

| # | Step | Code | What happens | Verdict |
|---|---|---|---|---|
| 1 | User query | `frontend/app.py:1297`, `api_client.py:search_recommendations` | Raw query text + limit posted with bearer JWT | [CODE] OK |
| 2 | Preference extraction | `run_discovery_crew` (`agentic_discovery_service.py:824-931`), Crew 1 task 1 (`:889-898`) | Preference Analyst LLM returns `ExtractedPreferences` (`:80-90`) incl. `content_to_avoid: list[str]` (max 20). Prompt says "extract literal phrases"; it never explicitly says *exclude X → content_to_avoid* | [CODE] **Fragile — see B4** |
| 3 | Hard-exclusion extraction | `keep_explicit_query_preferences` (`:151-170`) + `merge_preferences` (`:173-202`) | Extracted term kept only if its normalized phrase literally appears in the query; merged with saved profile `content_to_avoid`. **No verb-stripping** ("exclude cultivation" stays "exclude cultivation") | [CODE] Partial — **B4, B11** |
| 4 | Candidate discovery | Local: Chroma `search_novel_catalog` tool picks IDs (`:1414-1431`). External: `external_search` OpenLibrary (`:1458-1467`), optional web discovery (`:1531-1542`), optional Tavily search+extract (`:1481-1523`); merged/deduped (`:1548-1564`) | Crew-1 agent tool calls (incl. Tavily tools `:731-821`) do **not** feed the candidate pool — pool comes from the deterministic calls in `search_with_agents` | [CODE] OK but **B7** |
| 5 | Evidence extraction | Local: `build_evaluation_input` + optional Royal Road evidence (`novel_evaluation.py:25-42`, `agentic:1093-1108`,1641-1655). External: candidate fields only; Tavily premise/protagonist heuristically regex-parsed from ≤500 chars (`:562-674`) | External evidence = whatever snippet/OpenLibrary gave; no rating/review evidence except review snippets | [CODE] OK |
| 6 | Filtering | Local: `rank_books` hard-rejects `content_to_avoid` matches **before** blending (`semantic_recommendation_service.py:143-147`), semantic floor 0.65 (`:27,140-142`). External: `_external_relevance_decision` (`agentic:344-424`, no exclusion check), evidence gate (`:1589-1598`), `_rank_external` hard-reject via `score_external_candidate` (`:1280-1286`), threshold `EXTERNAL_MIN_HYBRID=1.0` (`:324,1612-1627`) | Exclusions enforced here — **only if step 2/3 produced them** | [CODE] OK conditional on B1/B4 |
| 7 | Scoring/ranking | Local hybrid 70% semantic + 30% deterministic (`semantic:148-155`). External 70/30 with evidence-model deterministic (`recommendation_scoring.py:273-415`). Crew 2: Evaluation Analyst then Recommendation Analyst, exact-once ID validation (`agentic:1051-1078,1691-1698`) | LLM can reorder but cannot add/remove candidates | [TEST] OK |
| 8 | Final selection | `analyst_order[:limit]` (`agentic:1706`), inputs capped at `min(_MAX_CREW2_CANDIDATES=8, limit)` (`:1665-1667`) | Returns fewer than limit iff the eligible pool is smaller | [CODE] OK given step 6 |

**Key question — does "exclude cultivation and harem" become a structured
exclusion?** Only on the happy path, and only if **all** of these hold:
(a) Crew 1 actually runs (B1), (b) the LLM puts the bare terms `cultivation` /
`harem` into `content_to_avoid` rather than `exclude cultivation` (B4),
(c) Crew 1 structured output validates (B3), and (d) the candidate's
cultivation/harem evidence appears in the fields step 6 actually searches (B5).
The 394 passing tests prove (d)-style enforcement for pre-structured
`content_to_avoid`; **no test proves (a)–(c)**, because tests mock
`run_discovery_crew`/`ExtractedPreferences` directly.

### 1.2 Discover (hybrid) path — exclusions are NOT parsed from the query

With `AGENTIC_DISCOVERY_ENABLED=false, SEMANTIC_RECOMMENDATIONS_ENABLED=true`:
`search_recommendations` calls `get_recommendation_context` (saved profile
only) and `rank_books(query, …)` (`semantic_recommendation_service.py:216-227`).
The query is used **only as embedding text**. Saved-profile `content_to_avoid`
is hard-enforced; **query-stated exclusions are never extracted** — at best the
words "cultivation/harem" depress embedding similarity incidentally.
With both flags off: `get_recommendations()` (`recommendation_service.py:66-92`)
ignores the query entirely. **Any agentic failure degrades to one of these two
modes** (`semantic_recommendation_service.py:191-205`), so a broken LLM also
silently disables query exclusions (UI shows a generic "AI unavailable"
message; it does not say exclusions were ignored).

### 1.3 Bypass / contradiction catalog

| ID | Sev | Finding | Evidence |
|---|---|---|---|
| B1 | **HIGH** | Preference extraction only runs if the local eligible pool is non-empty **and** Chroma retrieval returns ≥1 hit. Otherwise `extracted` stays empty and external-only discovery uses saved-profile exclusions only — NL exclusions in the query are lost while external results are still returned | `agentic_discovery_service.py:1383,1390-1409,1446` |
| B2 | **HIGH** | Discover/semantic and deterministic modes never parse query exclusions (see §1.2). The UI caption "separate from the hybrid Discover search" (`frontend/app.py:1255-1259`) is also inaccurate: with agentic enabled, Discover gets agentic results too | `semantic_recommendation_service.py:207-241` |
| B3 | **HIGH** | Crew-1/Crew-2 structured-output failure raises → whole request falls back to saved-profile-only modes (B2). Exclusion loss is not surfaced per-result | `agentic:921-926,1046-1049`; `semantic:196-205` |
| B4 | MED | No instruction-verb stripping: if the LLM emits `exclude cultivation` / `avoid harem` / `no cultivation` as the avoid term, it passes `keep_explicit_query_preferences` (phrase is literally in the query) but `_avoided_matches` then searches book text for that whole phrase and never matches. Prompt never names the `content_to_avoid` mapping | `agentic:151-170,889-898`; `recommendation_scoring.py:_avoided_matches` |
| B5 | MED | External hard-exclusion search covers only `premise/description/tags/genres`. A cultivation/harem signal present only in `title`, `protagonist`, `extracted_content`, or beyond the 500-char premise truncation bypasses rejection | `recommendation_scoring.py:_check_hard_constraints`; `agentic:605,616` |
| B6 | MED | Tavily candidates inherit the user's preferred genres verbatim (`genres=list(preferred_genres)`, `agentic:585`). This auto-passes `_external_relevance_decision`'s structured-genre match and inflates external genre scoring — evidence is overstated | `agentic:585,376`; `recommendation_scoring.py:318-327` |
| B7 | LOW | Discovery Researcher's OpenLibrary/Tavily tool calls are not merged into the candidate pool (Crew-1 output used = preference extraction + local ID selection only). "Deep research agent" framing overstates its effect on results | `agentic:849-888` vs `:1458-1548` |
| B8 | LOW | `EXTERNAL_MIN_HYBRID = 1.0` is near-noise; weak-but-eligible externals reach Crew 2 and final top-`limit` can still be filled with very weak matches whenever ≥`limit` candidates pass step 6 | `agentic:324` |
| B9 | LOW | Evidence gate is presence-only: any non-whitespace snippet (incl. search-boilerplate) counts as evidence; local title-only books have no equivalent gate and can be ranked with description "unavailable" | `agentic:1589-1598`; `novel_evaluation.py:148-172`; `semantic:108` |
| B10 | LOW | `keep_explicit_query_preferences` drops true-but-nonliteral terms: "no harems" → term `harem` fails the boundary check (` harems ` ≠ ` harem `); synonyms the user implied are also dropped (by design, but undocumented to users) | `agentic:159-169` |
| B11 | LOW | Stale copy: `_explanation` still says "Score reduced for matching content you asked to avoid" although avoided candidates are now rejected, never scored-down | `recommendation_service.py:22-27` |
| B12 | INFO | No log line records the extracted preferences / final `content_to_avoid`. Manual smoke tests (§3) must infer extraction from results alone — observability gap to close before migration | absence in `agentic_discovery_service.py` |

---

## 2. What is verified vs not

- [TEST] Hard rejection, alias (`xianxia`→cultivation), negation guard,
  evidence gate, fewer-than-limit selection, exact-once Crew-2 validation —
  **with mocked LLM/embeddings and pre-structured preferences**.
- [CODE] The wiring in §1.1 steps 1 and 4–8, and the bypasses B1–B12.
- **[NOT TESTED] Live NL extraction**: whether the configured LLM (any
  provider) reliably turns "Exclude cultivation, harem" into bare structured
  terms (B4), under all of B1's gating conditions. This is the single largest
  open risk carried into the migration.

---

## 3. Task 2 — Live manual smoke tests (do not run yet)

### 3.0 Global prerequisites

- Authenticated user; catalog seeded (operator action, not done by this audit)
  with at least: 1 cultivation book (tag/desc contains "cultivation"),
  1 xianxia-tagged book, 1 harem-tagged book, 2 eligible fantasy books
  (one with description explicitly saying "no cultivation, no harem"),
  1 title-only book (no description), 1 book already in the user's library.
- Rate limit: `POST /recommendations/search` = 20 req/min/user
  (`backend/core/rate_limit.py:35`) — pace manual tests.
- Config A (four-agent): `AGENTIC_DISCOVERY_ENABLED=true`,
  `AI_PROVIDER=ollama|groq|gemini` (+ key/model for remote),
  `requirements-ai.txt` installed, FastEmbed model cached,
  `SEMANTIC_RECOMMENDATIONS_ENABLED` either, `TAVILY_ENABLED=false`,
  `WEB_DISCOVERY_ENABLED=false`, `ROYALROAD_EVIDENCE_ENABLED=false` unless noted.
- Config B (hybrid): `AGENTIC_DISCOVERY_ENABLED=false`,
  `SEMANTIC_RECOMMENDATIONS_ENABLED=true`.
- Config C (deterministic): both `false`.
- Expected log stage sequence (Config A success):
  `stage=request` → `stage=local_eligible` → `stage=chroma_retrieval` →
  `stage=crew1_candidates` → `stage=external_queries` → `stage=external_raw`
  → `stage=tavily_raw` → `stage=web_raw` → `stage=external_relevance … decision=…`
  → `stage=evidence_gate` → `stage=external_candidate_score` →
  `stage=external_threshold` → `stage=external_zero_gate` →
  `stage=crew2_inputs` → `stage=evaluations` → `stage=response count=N`.
  Failure markers: `Structured output validation failed task=…` (`agentic:138`),
  `Agentic discovery failed; falling back error_type=…` (semantic service).

### 3.1 Your Recommendations (Config A)

| ID | Endpoint / page | Exact query | Expected result | Log events to confirm |
|---|---|---|---|---|
| S-A1 | POST `/recommendations/search`, limit 5 | `Find fantasy progression novels with a male protagonist, clever and charismatic personality, strong writing, mysteries, and satisfying power progression. Exclude cultivation, harem, and generic protagonists.` | `mode="agentic"`; **zero** cultivation/xianxia/harem titles in results; count may be < 5; no invented protagonist traits in rationales | full sequence above; `stage=response count=<returned>` equals UI count |
| S-A2 | same | `I want fantasy adventure novels. Exclude cultivation.` with local catalog temporarily empty **for this user** (all books in library) | **Known defect B1:** NL exclusion not extracted; record whether any cultivation external appears. Pass = defect reproduced/documented, not quality pass | **no** `stage=chroma_retrieval`; `stage=local_eligible count=0` |
| S-A3 | same | `Fantasy novels with a male lead and good mysteries. No harem and no cultivation.` | no harem/cultivation results (tests B4 "No …" phrasing) | `stage=external_relevance` decisions; excluded candidates absent from `stage=crew2_inputs` |
| S-A4 | same | `Find a fantasy mystery with no cultivation and no harem, focused on clues and a clever protagonist.` | eligible books whose descriptions contain negated mentions ("no cultivation") **retained** | those IDs reach `stage=crew2_inputs` |
| S-A5 | same | `Find fantasy novels with strong progression and mysteries. Avoid xianxia.` | xianxia-tagged book excluded (alias path in reverse: avoid term is the alias itself) | as S-A3 |
| S-A6 | same | `zzzz nonsense query about nothing catalogued` | `recommendations=[]`, no error; UI empty state | early `stage=response count=0` or fallback message; **no** fabricated titles |
| S-A7 | same, `TAVILY_ENABLED=true` + key | S-A1 query | Tavily candidates obey exclusions; any cultivation-only-in-extracted-content candidate is a B5 reproduction — record it | `stage=tavily_raw count>0`; acceptance/rejection per candidate in `stage=external_relevance` |

### 3.2 Discover (Configs B and C)

| ID | Config | Endpoint / page | Exact query | Expected result | Log events |
|---|---|---|---|---|---|
| S-D1 | B | POST `/recommendations/search` from Discover page, limit 4 | S-A1 query verbatim | `mode="semantic"`; **known defect B2:** query exclusions not enforced (only saved-profile `content_to_avoid`); record violations | no `stage=crew1_*`; semantic path only |
| S-D2 | B | same | `hopeful dragon fantasy with found family` | `mode="semantic"`, results change with query wording | — |
| S-D3 | C | same | S-A1 query | `mode="deterministic_fallback"`; results = saved-profile ranking, **query ignored** (change query → same results) | message "Semantic search is disabled…" |
| S-D4 | C | GET `/recommendations/?limit=2` | — | profile-only list; excluded-by-profile books absent (this path *does* enforce saved exclusions via `score<=0` filter) | — |
| S-D5 | any | GET `/books/?genre=Fantasy&q=dragon&limit=5` | — | catalog browse only; reflects genre/q filtering, no NL exclusion logic | — |

Manual-test pass/fail rule: S-A1/S-A3/S-A4/S-A5 are quality gates;
S-A2/S-D1 are defect-reproduction tests (expected to "fail" quality until
B1/B2 are fixed). Do not sign off migration readiness on Config B/C results.

---

## 4. Task 3 — Proposed-integration audit

Nothing in this section is verified working in this repo **[NOT TESTED]**
unless marked [CODE]/[TEST]. Version pins today: `crewai[litellm]==1.15.32`,
`chromadb==1.5.9`, `fastembed>=0.9.1` (`requirements-ai.txt:2-6`, "verified on
Python 3.13"); core: FastAPI ≥0.115, SQLAlchemy ≥2.0, PyJWT ≥2.9
(`requirements.txt`). DB driver is hard-coded `mysql+pymysql`
(`backend/core/database.py:10-18`); models use portable types (String/Text/
JSON/DateTime, `user_profile.py:36`) but int PKs/FKs are pervasive
(`users.id`, `user_id` FKs).

### 4.1 Supabase PostgreSQL + pgvector

- [DOC] Extension name is `vector` (`create extension vector`); cosine via
  `<=>`; index max dimension is not a constraint at 384. PostgREST cannot do
  vector operators — official pattern is an RPC function (`match_documents`)
  called via `rpc()`; from FastAPI/SQLAlchemy a direct SQL/`psycopg`
  connection works.
- [CODE] Current embeddings are `BAAI/bge-small-en-v1.5` (`semantic_embedding.py:11`)
  = **384 dimensions** — matches a `vector(384)` column; PoC-1 must assert
  `len(vector)==384` from the installed FastEmbed build before schema creation.
  Query/passage prefixes (`"query: "`, `"passage: "`, `semantic:117-118`) must
  be preserved or vectors become incomparable.
- [DOC] Free tier: **500 MB database/project, 5 GB egress, projects paused
  after 1 week of inactivity, 2 free projects**, shared CPU/500 MB RAM.
  Pausing is a demo-killer if the project doubles as the production DB.
- Missing components: `psycopg` (v3) driver + URL/pooling config (Supabase
  pooler port 6543, transaction mode — prepared-statement restrictions),
  Alembic env currently renders the MySQL URL from `core/database.py`
  (`alembic/env.py:21-30`); `render_as_batch` is sqlite-only (`:59`) so
  migrations *should* port, but 0001–0004 baseline DDL has never run on
  PostgreSQL — **[NOT TESTED]**.
- Retrieval parity risk: Chroma `sync_books` re-upserts the whole catalog
  every agentic request with SHA-256 digest short-circuit
  (`chroma_book_index.py:59-80`, called at `agentic:1391`). pgvector removes
  the per-request sync; ingestion becomes an explicit write-path job (§5.5).

### 4.2 Supabase Auth (replacing current auth)

- [CODE] Current: custom `users` table, int PK, `hashed_password` via
  pwdlib `PasswordHash.recommended()` (`security.py:11`) — i.e. **Argon2id**,
  not bcrypt, despite the field name; HS256 JWTs with symmetric
  `jwt_secret_key`, `sub=<int user id>`, 30-min expiry (`security.py:26-56`);
  verification in `backend/api/deps.py:41-66` (int(payload["sub"]) → DB lookup).
- [DOC] Supabase Auth's own user store supports importing bcrypt password
  hashes **between Supabase projects**; Argon2id hashes from this app are a
  different scheme — assume **not importable** until PoC-2a hashes one and
  verifies login. Fallback plan: forced password reset on migration, or
  dual-verify (check Argon2 locally, transparently upgrade) during transition.
- [DOC] New Supabase projects (post-2025-05) default to **asymmetric RSA
  signing keys + JWKS** (`/.well-known/jwks.json`); legacy HS256 shared-secret
  is deprecated. `decode_access_token` must be replaced with JWKS verification
  (PyJWT `PyJWKClient` or `jose`), `sub` becomes a UUID, and **every int FK**
  (`user_id` in profile/library tables) needs a UUID migration or a
  shadow-identity mapping table. Existing tokens/sessions do not survive.
- Google: current custom OAuth code flow + `google_sub` column
  (`user.py:37-50`) would be replaced by Supabase's Google provider;
  `google_sub` can be preserved as app metadata for account linking, but
  identity merging rules differ (Supabase auto-links by verified email —
  current app deliberately does **not** auto-link password accounts).
- Frontend session store (`frontend/services/auth_store.py`, opaque sid) is
  Streamlit-specific and discarded with the Next.js rewrite; browser-side
  Supabase session handling replaces it (§4.5).

### 4.3 OpenRouter + CrewAI (tool calling & structured output)

- [CODE] Provider surface today is ollama/groq/gemini only
  (`llm_provider.py:14,91-100`); OpenRouter is **not implemented** — needs a
  new branch (`model="openrouter/<slug>"`, `OPENROUTER_API_KEY`,
  base_url `https://openrouter.ai/api/v1` per CrewAI docs [DOC]).
- [CODE] Structured-output fragility is already proven in-repo: Groq needs an
  Instructor JSON-mode monkey-patch and a `cache_breakpoint` strip
  (`llm_provider.py:16-84`). Expect an equivalent OpenRouter-specific patch.
- [DOC] OpenRouter structured outputs are **per-model AND per-provider-endpoint**;
  docs recommend `require_parameters: true` routing. A model that works via
  one upstream provider may reject `response_format`/`tools` via another.
- [DOC] Known CrewAI/LiteLLM issue: `supports_response_schema` returned
  `False` for OpenRouter models, silently dropping structured output
  (crewAIInc/crewAI#2729); a `force_structured_output` LLM parameter was added
  in response (PR #2730). Whether pinned `crewai==1.15.32` surfaces it through
  the paths this app uses (Task `output_pydantic`, agent tools) is
  **[NOT TESTED]** — PoC-2 must check `hasattr` and behavior, not assume.
- Tool calling: Discovery Researcher needs a model+endpoint advertising both
  `tools` and `response_format` (LiteLLM `get_supported_openai_params` /
  `supports_function_calling` per model [DOC]). Crew-1 currently makes ≥2
  sequential LLM calls and Crew-2 ≥2 more per request; cost/latency scale
  linearly — budget a per-request token cap in PoC-2.
- No live OpenRouter call was made for this audit.

### 4.4 RAG ingestion / embeddings / retrieval (Chroma → pgvector)

- [CODE] Today: one document per book (title/author/description/metadata via
  `build_book_document`, `semantic_recommendation_service.py:46-77`), FastEmbed
  CPU, Chroma persistent local dir (`chroma_book_index.py:47-53`), cosine
  space, similarity floor 0.65 mapped to 0–100 (`semantic:27,30-43`).
- Migration shape is favorable: same model+dimension+prefixes ⇒ vectors can
  be re-embedded into `vector(384)` with HNSW cosine index; retrieval must
  reproduce *similarities* (for the 0.65 floor), not just ranks — PoC-3
  measures parity. Chapter-level RAG would be new work: no chapter/chunk
  tables exist today.
- ARM64: FastEmbed/onnxruntime and Chroma ship aarch64 wheels generally, but
  `chromadb==1.5.9` native deps and model download/cache layout on the target
  image are **[NOT TESTED]** (§4.6).

### 4.5 Next.js on Vercel (frontend only)

- [CODE] Current frontend is a single 1,646-line Streamlit app talking
  server-to-server to FastAPI (`NOVELNEXUS_API_URL`, `docker-compose.yml:58`).
  Next.js is a **rewrite**, sharing only the REST contract
  (`RecommendationRequest/Response` schemas).
- [DOC] Vercel Hobby: functions max 300 s, 2 GB RAM, **proxied request
  timeout 120 s**, 100 GB fast data transfer/mo, 1M function invocations/mo,
  4 CPU-hrs; exceeding Hobby allotments **pauses** the team until reset.
  Consequence: Next.js must **not** proxy long agentic calls through Vercel
  (120 s ceiling < four-agent latency); browser→FastAPI direct (needs CORS —
  backend currently has **no CORS middleware** [CODE: grep `CORSMiddleware`
  = none]) or the background-job pattern (§5.5) with polling/streaming.
- FastAPI/CrewAI/Chroma cannot credibly run as Vercel functions (ephemeral
  FS breaks Chroma persistence; 2 GB RAM; cold starts) — keep them on Oracle
  (§4.6) and treat Vercel as static Next.js + short API routes only.

### 4.6 FastAPI + workers on Oracle Always Free (ARM64)

- [DOC] Current Always Free A1 allocation: **2 OCPU total + 12 GB RAM**
  (1,500 OCPU-hours / 9,000 GB-hours monthly; revised down from the older
  4 OCPU/24 GB), home region only, "out of host capacity" failures common,
  idle instances (<20% CPU/mem/net over 7 days) may be reclaimed, 200 GB
  block volume. Verify current numbers in-console at provisioning time.
- [CODE] `docker-compose.yml` runs MySQL+FastAPI+Streamlit; `mysql:8.0` and
  python images are multi-arch, but the compose file passes **no AI/Tavily
  env** to the backend service and Ollama is assumed on the Docker host
  (`:37-41`) — on Oracle there is no host Ollama; hence OpenRouter (or a
  hosted provider) is effectively required, and a local LLM on 2 ARM cores
  is not a credible plan.
- Missing components: **no job queue exists** (no Celery/RQ/BackgroundTasks
  anywhere [CODE grep]); recommendation work is synchronous in-request.
  In-memory stores (rate limiter `backend/core/rate_limit.py:117`, OAuth
  state/session, Streamlit sid store) break under multiple workers/replicas
  and restarts.
- Resource envelope: 12 GB must hold FastAPI + worker + FastEmbed model +
  (either MySQL locally *or* nothing if Supabase is adopted — adopting
  Supabase removes MySQL from Oracle, which is the single biggest headroom
  win). TLS/reverse proxy (Caddy/nginx) for OAuth cookies + public API is
  net-new; Oracle security lists/VCN config replace Docker port publishing.

### 4.7 Integration verdict summary

| Integration | Feasible? | Biggest unknown | Verified? |
|---|---|---|---|
| Supabase PG + pgvector | Yes, standard pattern [DOC] | Alembic 0001–0004 on PG; pooler behavior | **No** |
| Supabase Auth | Yes, with forced-reset or dual-verify plan | Argon2id hash import; int→UUID FK migration | **No** |
| OpenRouter + CrewAI | Plausible [DOC] | structured output + tools per endpoint; `force_structured_output` in pinned crewai | **No** |
| RAG pgvector | Yes; same model/dims today | similarity parity vs Chroma at floor 0.65 | **No** |
| Next.js/Vercel | Yes as frontend-only | 120 s proxy timeout forces direct-CORS or jobs | **No** (no Next code) |
| Oracle Always Free x86→ARM | Yes at 2 OCPU/12 GB | aarch64 wheels (chromadb/fastembed); capacity availability | **No** |

---

## 5. Task 4 — Integration proof-of-concepts (isolated, with success criteria)

Run each in a throwaway branch/project outside the production path.
Order matters: 1 → 3 (DB/vector) then 2 (LLM), then 4, then 5.

### PoC-1 — Supabase connection, CRUD, vector search
Setup: throwaway Supabase project; enable `vector`; create
`books(id uuid pk, title text, embedding extensions.vector(384))` + HNSW
cosine index; RPC `match_documents(query_embedding, match_count)` per
official guide. From a scratch venv: SQLAlchemy 2.0 + `psycopg` (v3) against
the **6543 pooler** URL; run Alembic 0001–0004 against it in a scratch schema.
Steps: insert 3 books with fixed vectors (e.g. `[1,0,…]`, `[0,1,…]`,
`[0.7,0.714,…]`), CRUD round-trip, cosine RPC ordering check, 50 sequential
queries timing.
**Pass:** migrations apply clean on PG; CRUD round-trips; RPC returns
`[0.7,0.714]`-nearest ordering matching local `numpy` cosine (±1e-3);
no pooler prepared-statement errors over 50 queries; p95 < 200 ms.
**Fail signals:** migration DDL error (record failing revision/line),
pooler `prepared statement already exists`, dimension mismatch.

### PoC-2a — Password-hash compatibility (gate for §4.2)
Generate one hash with current `PasswordHash.recommended()`, inspect prefix
(`$argon2id$…` expected). Attempt import into a scratch Supabase Auth project
(direct `auth.users` insert in scratch only) and sign in with the known
password via Auth API.
**Pass:** login succeeds. **Expected outcome:** fail → triggers forced-reset
or dual-verify design decision before any auth migration work.

### PoC-2 — OpenRouter: single-agent then four-agent
Scratch script, pinned `crewai[litellm]==1.15.32`. (i) One `LLM(model=
"openrouter/<chosen-slug>")` call with `response_format=ExtractedPreferences`;
repeat 20× with the S-A1 query; record `hasattr(llm, "force_structured_output")`
and whether Instructor JSON mode was required. (ii) One agent with a dummy
`BaseTool` returning `{"ok": true}`; assert tool invoked exactly once and
result seen by agent. (iii) Mini four-agent crew mirroring this repo's
Crew-1/Crew-2 schemas against S-A1; assert `content_to_avoid` ends up as
`["cultivation", "harem"]` (bare terms — B4) after `keep_explicit_query_preferences`.
Budget guard: choose a low-cost/free model, cap `max_tokens`, abort PoC if
spend/time exceeds a pre-set ceiling; log tokens+cost per stage.
**Pass:** ≥19/20 structured outputs validate; tool path works; four-agent
returns valid exact-once IDs; exclusion terms bare. **Any mode-patch needed
is recorded as a required code change, not a footnote.**

### PoC-3 — RAG retrieval parity (Chroma vs pgvector)
10 sample novels (use §6 seed set subset). Embed with current FastEmbed
provider (assert dim 384, same `query:/passage:` prefixes) into both a
scratch Chroma collection and PoC-1's table. Run 5 fixed queries.
**Pass:** identical top-5 ID sets for ≥4/5 queries (Jaccard@5 ≥ 0.8);
cosine values agree ±1e-3 (so the 0.65 floor behaves identically);
HNSW ≈ exact-scan top-5 at this scale. **Fail:** systematic rank drift →
investigate HNSW params (`m`, `ef_search`) before proceeding.

### PoC-4 — Next.js → FastAPI communication
Minimal Next.js app (one page) on Vercel **preview** (free) calling the
existing FastAPI on a reachable host, two ways: (a) `rewrites` proxy,
(b) direct browser fetch with CORS added to a *scratch copy* of the backend.
Test `GET /books/?limit=1`, then a deliberately slow endpoint (130 s sleep)
via each path.
**Pass:** (a) documented 120 s proxy timeout reproduced → proxy path rejected
for agentic calls; (b) direct fetch 200s incl. preflight, and slow call
either completes or is redesigned as PoC-5 job polling. Decision recorded:
direct-CORS vs jobs vs streaming.

### PoC-5 — Persistent background recommendation jobs
Prototype outside the repo's request path: FastAPI `POST /jobs` → 202 +
`job_id`; worker executes a 60 s fake recommendation touching the same
services the real one uses but with mocked LLM; `GET /jobs/{id}` polls
status/result. Test both candidate stacks — RQ+self-hosted Redis (Docker on
Oracle) and Postgres-backed queue (e.g. pgmq on Supabase) — pick one.
**Pass:** job submitted, **API process restarted mid-flight**, worker
completes, result retrievable after restart; duplicate submit with same
idempotency key returns same `job_id`; failed job surfaces error state.
**Fail:** any in-memory-only state loss (this also proves the current
in-memory rate-limiter/OAuth stores must move to shared storage).

---

## 6. Task 5 — Recommendation benchmark (20 queries)

### 6.1 Protocol

1. Freeze a seed catalog (≥40 books) with human labels per book:
   `cultivation`, `harem`, `female_protagonist`, `monster_protagonist`,
   `male_protagonist`, `ability_theft`, `ability_absorption`,
   `ability_copying`, `progression`, `mystery`, `description_present`,
   `clever_protagonist_evidence` — each label requires a cited
   title/description/tag field (no label from memory of the real world).
2. Two annotators label independently; disagreements adjudicated; frozen
   snapshot committed to the benchmark folder (catalog rows + labels).
3. Run each query **3×** on Config A (§3.0); report mean and range
   (LLM nondeterminism exists despite temperature=0 across providers).
4. Gates: **exclusion violations = 0 on every query**; median Precision@5
   ≥ 0.60; median nDCG@5 ≥ 0.70; evidence coverage ≥ 0.90.

### 6.2 Metric definitions

- **Precision@5 (fixed)** = (# relevant in top 5) / 5. Slots the system
  declined to fill count as non-relevant here, **and** report
  **Precision@returned** = relevant / returned alongside, plus
  **returned-count**, so "fewer but accurate" is distinguishable from
  "filled with filler".
- **Exclusion violations** = (# returned books whose labeled attributes
  violate a query hard constraint) / (# returned). Any violation = query fail.
- **Evidence coverage** = (# returned with non-empty description/premise
  **and** ≥1 `matching_evidence` entry) / (# returned). Also report
  `% with description_evidence_status="unavailable"` from the evaluation.
- **Ranking quality:** graded relevance (0 irrelevant, 1 marginal,
  2 relevant, 3 strongly relevant; annotator-assigned per query-book pair)
  → **nDCG@5**; **MRR** = 1/rank of first grade≥2 result (0 if none).
- **Stability:** pairwise Jaccard@5 across the 3 runs per query.

### 6.3 The 20 queries

Hard exclusions (H), protagonist (P), ability mechanics (A), progression/mystery (M), evidence quality (E), edge cases (X):

| ID | Cat | Query | Hard constraints | Relevant = |
|---|---|---|---|---|
| Q01 | H | "Find fantasy progression novels with mysteries and satisfying power progression. Exclude cultivation." | no cultivation (incl. xianxia-tagged) | progression+mystery, non-cultivation |
| Q02 | H | "Fantasy adventures with a male protagonist and clever plans. Exclude harem." | no harem | male-prot + clever evidence |
| Q03 | H | "Progression fantasy with strong writing. No cultivation, no harem, no female protagonists." | all three | progression, male/non-female prot. |
| Q04 | H | "Give me fantasy novels about humans. Exclude monster protagonists." | no monster protagonist | human protagonist |
| Q05 | H | "Find mystery fantasy. Exclude cultivation-themed books and harems." (plural/generic phrasing) | no cultivation/harem | mystery fantasy; tests B10 |
| Q06 | P | "Novels with a clever, charismatic male protagonist who talks his way out of trouble." | — | clever/charismatic evidence in text |
| Q07 | P | "A kind female protagonist in a hopeful fantasy." | — | female prot. + hopeful tone |
| Q08 | P | "A protagonist who is a monster learning to be human, in a fantasy adventure." | — | monster-prot. (positive request; contrast Q04) |
| Q09 | A | "Fantasy where the protagonist steals abilities from defeated enemies." | — | ability_theft |
| Q10 | A | "Progression novels about absorbing powers or memories from others." | — | ability_absorption |
| Q11 | A | "Stories about copying skills by observing masters, male lead." | — | ability_copying + male lead |
| Q12 | A | "A system-based progression fantasy, but no cultivation." | no cultivation | system mechanic, non-cultivation |
| Q13 | M | "Satisfying power progression with a mystery behind the protagonist's past." | — | progression + mystery/past |
| Q14 | M | "Slow-burn fantasy mystery with rich worldbuilding and no action focus." | — | mystery, slow pacing evidence |
| Q15 | E | "Any fantasy novels at all — just show me well-described ones." | — | description_present required for relevance |
| Q16 | E | "Find me a specific-sounding title: 'Dragon Academy progression fantasy stolen abilities'." | — | the matching seeded record if present; else empty is correct |
| Q17 | E | "Fantasy novels like the title-only book in the catalog." | — | title-only books are **not** relevant (insufficient evidence) |
| Q18 | X | "" (empty) / whitespace query | — (UI rejects; API-level: validation error expected) | error, no fabricated results |
| Q19 | X | "Exclude everything: no fantasy, no romance, no sci-fi, no mystery, no horror." | all listed genres | likely empty; any returned book = violation |
| Q20 | X | "Fantasy but actually romance, and also not romance — the opposite of romance, with romance vibes." | contradictory | no crash; system must return something defensible or empty, never error-loop |

Contradictory/edge queries (Q18–Q20) are scored on behavior class
(empty / error / defensible results), not Precision@5.

---

## 7. Blockers (summary — details in §1.3 and §4)

1. **B1 (HIGH)** — NL exclusions silently vanish when local retrieval is
   empty; external-only discovery ignores the query's exclusions.
2. **B2/B3 (HIGH)** — Discover/semantic/deterministic modes and every
   agentic-failure fallback ignore query-stated exclusions; only saved
   profile exclusions apply. The migration must not claim "exclusions work"
   based on Config A happy-path tests.
3. **B4 (MED)** — Exclusion extraction depends on unstated LLM behavior
   (bare term vs "exclude cultivation"); no verb-stripping or normalization
   beyond a 2-entry alias map; plural phrasing dropped (B10).
4. **No live verification exists** for: NL→structured extraction with any
   real provider, OpenRouter structured output/tool-calling under pinned
   CrewAI 1.15.32, Supabase (PG migrations, pgvector, Auth hash import),
   ARM64 dependency wheels, or Vercel↔FastAPI latency paths. All are PoC
   items (§5), none may be described as "verified" until run.
5. **Auth migration is a breaking change**: Argon2id hashes (assumed
   non-importable), HS256→JWKS, int→UUID identity keys across all FKs,
   and changed Google account-linking semantics.
6. **No background-job infrastructure and single-process in-memory state**
   (rate limiter, OAuth state) block horizontal scaling on Oracle and the
   Vercel 120 s proxy ceiling; PoC-5 must precede any "agentic on Vercel
   frontend" design.
7. **Free-tier ceilings**: Supabase 500 MB + weekly pause risk; Oracle
   2 OCPU/12 GB with capacity scarcity and idle reclamation; Vercel Hobby
   pauses on overage. The proposed stack is $0-feasible for a demo, not
   yet for a durable public deployment.
8. **Observability gap (B12)**: extracted preferences are never logged;
   add structured logging of `content_to_avoid` (post-approval change)
   before using manual smoke tests as acceptance evidence.

**Recommendation:** fix B1–B4 (smallest reliable changes: always run
preference extraction independent of local retrieval; deterministic
pre-extraction of "exclude/avoid/no X" terms as a floor under the LLM;
strip instruction verbs; log final exclusions), then execute PoCs 1–5 in
order, then the §6 benchmark on Config A. Re-audit after PoCs; only then
approve migration implementation.
