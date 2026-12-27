# NovelNexus — Live AI Research & Novel Recommendation Engine
## Comprehensive Architecture & Integration Audit (READ-ONLY)

**Date:** 2026-12-10 · **Deliverable:** this report only. No code, schema,
`.env`, `.gitignore`, dependency, or data changes were made; no dataset
import, no cloud resources, no installs, no live/paid API calls, no model
downloads. Existing uncommitted work (Phases 1/2A/2B-1/2C) is preserved.

**Evidence labels:** `[VERIFIED]` observed this session (code read, tests,
read-only SELECTs, git metadata) · `[CODE]` traced in code, not runtime-
verified live · `[EXTERNAL]` official vendor docs retrieved 2026-12-10 ·
`[PROPOSAL]` recommended design · `[UNVERIFIED]` cannot be confirmed
without a live call, which this audit forbids.

**Prior evidence reused (not repeated in full):**
`PRE_MIGRATION_VALIDATION.md`, `RECOMMENDATION_INTELLIGENCE_BASELINE.md` +
`RECOMMENDATION_BENCHMARK_PHASE2.json`, `PHASE2B1_IMPLEMENTATION_REPORT.md`,
`reports/PHASE2C_CATALOG_AUDIT.md` + `data/catalog_seed_50.json/.csv`,
`reports/PHASE3_COMPREHENSIVE_ARCHITECTURE_AUDIT.md` (provider/cloud research
dated today is reused and cited as such).

**Test evidence:** full suite 434 passed / 0 failed this week
(`pytest --basetemp=<approved-temp>`; default-temp WinError 5 errors are an
environment artifact, documented in the Phase 3 report). All external HTTP
in tests is mocked.

---

## 1. Executive summary

**The user vision is achievable with mostly-existing components — but not
with the current wiring.** NovelNexus already contains a Tavily
search+extract client, an Open Library client, HTML site adapters, an
SSRF-safe fetcher with robots.txt respect, budgeted research tools, an
evidence-carrying `ExternalCandidate` model, hard-constraint scoring, and
work-level dedupe. What it lacks is an **orchestrator that runs live
research as a first-class, parallel, budget-capped stage** instead of
gating it behind two default-off feature flags, sequential fetching, and a
four-agent CrewAI layer whose quality has never been measured live.

**Recommended architecture (decision up front):** a **deterministic Python
research orchestrator** (no CrewAI in the request path) executing:

`parse (rules first, ≤1 optional LLM call) → plan queries (templates +
rules) → parallel discovery (catalog + Open Library + Tavily [Exa optional])
→ parallel evidence extraction (top pages only) → cross-source dedupe →
hard-constraint filter → evidence-backed ranking → optional single LLM
rerank → templated explanations with source links → persist discoveries +
feedback → async deep-research job when the sync budget is exhausted`.

**The database becomes one candidate source among several** — queried in
parallel, never a gate. If the catalog cannot satisfy a query, live
research still runs within a strict credit/time budget; richer research
continues in a background job whose results are cached and merged later.

**The binding constraints at $0 are quotas, and they are quantifiable:**

| Resource | Free quota `[EXTERNAL]` | Practical research volume |
|---|---|---|
| Tavily Researcher | 1,000 credits/mo; basic search=1cr, advanced=2cr, extract=1cr/5 URLs | Research-lite sync request (3 basic + 5 extracts ≈ 4cr) → **~250 requests/mo**; deep job (≈12cr) → ~80/mo |
| Exa Starter | $10 credits/mo (≈2,500 Lite searches at $4/1k; Contents $1/1k pages) | **~10× Tavily's search volume** — the quota-relief valve (search-only adapter is new code) |
| Groq free | 30 RPM / 1,000 RPD / 200K tokens/day (org) | ≤2 small calls/rec → ~100–500 recs/day |
| OpenRouter `:free` | 20 RPM / **50 req/day** without ≥$10 credit history | Fallback only |
| Gemini free | per-project limits (console-only); free-tier data-use caveat | Optional; privacy decision required |

No unlimited free operation is promised: the design hard-stops at quotas
(ledger-counted, never PAYG auto-billing), degrades to catalog+rules-only
mode, and says so in the UI.

**Smallest viable sequence:** (1) fix Tavily budget accounting + parallelize
fetches + ungate live research behind the orchestrator with a sync time/
credit budget; (2) import Phase 2C seed (separate approval) + gold-v2
benchmark including live-research expectations; (3) worker + PG job queue +
feedback capture; (4) DB migration PoC; (5) Next.js. Detailed in §14.

---

## 2. Existing architecture and code-path audit

### 2.1 Request path today `[VERIFIED by code trace; live LLM path UNVERIFIED]`

`POST /recommendations/search` (`backend/api/recommendations.py:30-43`,
20 req/60s/user) → `search_recommendations`
(`backend/services/semantic_recommendation_service.py:181`):

1. **Agentic** (only if `AGENTIC_DISCOVERY_ENABLED`, **default False**,
   `backend/core/config.py:42`): CrewAI Preference Analyst → Discovery
   Researcher (tools below) → Evaluation Analyst → Crew 2 Recommendation
   Analyst (`backend/services/agentic_discovery_service.py:824-1100`,
   exact-once ID validation `:1086/:1092`, Crew2 capped at 8 candidates
   `:75`). Researcher tools (`:893-898`): catalog search (once),
   Open Library external search, `tavily_search`, `tavily_extract`;
   `max_iter=3`.
2. **Semantic** (only if `SEMANTIC_RECOMMENDATIONS_ENABLED`, **default
   False**, `:37`): Chroma cosine (floor 0.65) hybridized 0.7/0.3 with
   deterministic; local-only candidates.
3. **Deterministic fallback**: profile-driven scoring with Phase 1 query
   exclusions + Phase 2B-1 morphology/dedupe/query-aware fallback.

External candidates enter **only** through the agentic path today.
The semantic/deterministic paths never perform live research — this is the
central architectural gap relative to the vision. Frontend: both Discover
(`frontend/app.py:910`) and Your Recommendations (`:1297`) call this one
endpoint; Home/browse use `GET /books/`. `[VERIFIED]`

### 2.2 Live-research components that already exist

| Component | Location | What it does |
|---|---|---|
| Tavily search client | `web_discovery_service.py:316-402` | POST `/search`, per-process cache (TTL 3600s), budget object, results `{query,url,title,content,score}` |
| Tavily extract client | `web_discovery_service.py:405-466` | POST `/extract`, URL cache, budget object |
| Tavily candidate builder | `agentic_discovery_service.py:573+` | Parses title/author/premise/status heuristically from snippet+extract; `extracted_genres=[]` (Phase 1 honesty fix); provenance flags |
| Query builder | `agentic_discovery_service.py:516-570` | ≤6 queries: 3 `site:` queries (royalroad/novelupdates/novelfire) + preference/avoid/raw fallbacks |
| Direct page fetch | `web_discovery_service.py:181-230`, `web_security.py` | SSRF-safe fetch, robots.txt check (best-effort, cached), blocked domains (reddit/goodreads `:86`), per-domain min interval 1.0s, size limits |
| Generic extraction | `web_discovery_service.py:513-596` | Site-adapter-first, else h2/h3 heuristic extraction to `ExternalCandidate` |
| Site adapters | `site_adapters.py` | RoyalRoad (`:28`), ScribbleHub (`:106`), Wattpad (`:175`, JS-limited), FantasyBookReview (`:241`), RFantasy (disabled registrations `:317-323`) |
| Open Library client | `external_book_source.py` | Search + dedupe + graceful degradation; canonical/alt titles, languages |
| Royal Road evidence | `royalroad_evidence_service.py` | **API.SH** ratings/reviews with persisted **credit ledger** (`credit_ledger.py`, monthly cap 500 default) — the codebase's best quota pattern; API.SH is a metered third party |
| Evidence model | `external_book_source.py:23-76` | `ExternalCandidate`: evidence_urls, review_snippets w/ domains, verification_status, confidence_level, metadata_provenance, discovery_provider |
| Hard-constraint scoring | `recommendation_scoring.py:330-420` | `_check_hard_constraints`, `score_external_candidate` (0 on insufficient evidence), category weights |
| Work dedupe | `work_dedupe.py` | Normalized title+author grouping (Phase 2B-1) |

### 2.3 Code-verified defects in the current research path

1. **Everything is off by default.** `web_discovery_enabled`,
   `tavily_enabled`, `agentic_discovery_enabled`,
   `semantic_recommendations_enabled`, `royalroad_evidence_enabled` all
   default `False` (`config.py:37-93`). Live behavior therefore depends
   entirely on `.env` flags (values not inspected). The vision's "live
   research" cannot be assumed active. `[VERIFIED]`
2. **Tavily budget accounting does not match actual API calls.**
   `_tavily_search` decrements the budget **once** (`:333-339`) then loops
   **all** queries making one paid call each (`:341-402`);
   `_tavily_extract` decrements once then fetches all uncached URLs
   (`:434-447`). The older `_tavily_urls` path (`:233`) ignores budget
   entirely. Defaults "4 basic / 2 advanced / 8 extracts" therefore do
   **not** bound real credit consumption. `[VERIFIED]`
3. **All network stages are sequential.** Tavily searches loop serially;
   `web_search_many` fetches up to 8 pages serially (`:685-711`). No
   parallelism anywhere in discovery. `[VERIFIED]`
4. **Query builder wastes domains and mishandles negation.**
   `_TAVILY_DOMAINS` lists 5 (`:507-513`) but only the first 3 are ever
   queried (`:544`); the "avoid" query appends the avoided term as a
   positive search term (`:556`) — downstream filtering saves correctness,
   but the query itself is counterproductive. `[VERIFIED]`
5. **Heuristic field extraction is fragile.** Publication status =
   regex `complete` anywhere in page text (`:621-624`, false positives);
   author = `by <Name>` regex (`:611`); protagonist only when text literally
   says "protagonist is X" (`:637`). Acceptable as low-confidence signals,
   unacceptable as verified facts — currently `verification_status` is set
   to `partially_verified` whenever an extract exists (`:626`), which
   overstates regex-derived fields. `[VERIFIED]`
6. **No streaming/progressive results.** No SSE/StreamingResponse anywhere
   (grep-verified); the endpoint is single-shot JSON. Parallel-to-user
   research requires a new job/status contract. `[VERIFIED]`
7. **In-memory everything.** Tavily caches, budget objects, OAuth state,
   rate limiter — per-process only. Multi-worker deployments would
   multiply quota spend and lose caches. `[VERIFIED]`
8. **CrewAI coupling.** Research quality is entangled with agent prompts,
   `output_pydantic` validation, and tool-calling model requirements
   (§6). The deterministic parts (query building, candidate building,
   scoring) are already plain functions — they can be reused without
   CrewAI. `[VERIFIED]`

### 2.4 Data layer today

MySQL (books/genres/themes/tags/users/profiles/library; live: 3 books,
13 users, 6 profiles, 1 library entry, **0 books linked to metadata**),
Chroma `novelnexus_books` (3 docs), FastEmbed bge-small-384 lazy-loaded.
Phase 2C seed (50 records: 46 verified bibliographic + synopsis, 4 partial)
exists on disk, gitignored, **not imported** (per standing instruction).
Full audit: Phase 2C report §2. On an 8 GB dev machine, CrewAI+LiteLLM+
Chroma+FastEmbed co-resident is heavy; embeddings already lazy-load
(`semantic_embedding.py`), which the new design keeps. `[VERIFIED]`

---

## 3. Existing discovery integration status table

| Integration | Exists? | In pipeline? | Real external search? | Usable content? | Structured candidates? | Failure/timeout handling | Cost / limits | Auth? | Legal/robots/anti-bot | Enabled default? | Tested? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Open Library** | ✅ `external_book_source.py` | ✅ (agentic tool + fallback) | ✅ Public JSON API | ✅ Work/edition descriptions | ✅ Titles/authors/subjects/covers | ✅ Degrades to [] | Free, no key; be polite w/ UA | No | Permissive public API | Via agentic flag | Mocked tests + **live-verified in Phase 2C** (69 titles fetched) |
| **Tavily** | ✅ `web_discovery_service.py:233-466` | ✅ (agentic tools + `web_search_many`) | ✅ `/search` + `/extract` | ✅ Snippets + extracted page text | ⚠️ Heuristic parse (§2.3.5) | ✅ 401/402/403/429 → skip; timeouts; caches | **1,000 cr/mo free**; basic=1cr, adv=2cr, extract=1cr/5 URLs `[EXTERNAL]` | API key | Search-engine indexing of public pages — legitimate discovery route for sites that block direct fetch | **No** (`tavily_enabled=false`) | Mocked only (18 tests); **live UNVERIFIED** |
| **Exa** | ❌ Removed (grep-verified 0 code) | ❌ | — (was search) | — | — | — | $10 cr/mo free ≈2,500 Lite searches `[EXTERNAL]` | API key | Same legitimate-index model as Tavily | n/a | Historical only |
| **Royal Road** | ✅ adapter + evidence svc + importer | ✅ (adapter, importer, tool) | ⚠️ Direct fetch + API.SH ratings | ⚠️ 403 anti-bot observed (Phase 2C) | ✅ When fetch works (title/author/desc/cover) | ✅ Evidence svc: credit ledger, caps, timeouts | API.SH **metered credits** (monthly cap in config); direct fetch free but blocked | API.SH key for evidence | robots permits `/fiction/`; live bot-management 403 — **must not bypass** | **No** (evidence off) | Fixture tests ✅; live fetch ❌ 403 |
| **Scribble Hub** | ✅ adapter `:106` | ⚠️ Via Tavily indexing/user-supplied URL only | ❌ Direct fetch 403 (Cloudflare) | ❌ (direct) | ✅ When content obtained legitimately | ✅ Adapter returns [] on failure | — | No (direct) | Anti-bot; use search-index snippets/extract instead | Adapter present | Fixture tests; live direct ❌ |
| **Wattpad** | ⚠️ adapter `:175` | ⚠️ Same as SH | ❌ JS-rendered pages | ⚠️ Limited | ⚠️ Partial | ✅ [] on failure | — | No | JS/anti-bot limitations | Adapter present | Fixture only; **UNVERIFIED live** |
| **Novel Updates** | ❌ No adapter/code | ⚠️ Only as Tavily `site:` domain hint (`:509,:886`) | ❌ No public API; ToS restricts scraping | ⚠️ Via search-index snippets only | ⚠️ Snippet-grade | n/a | — | No | No bulk scraping; discovery via search engines is the legitimate route | n/a | Homepage probed 200 (Phase 2C); series pages not fetched |
| **NovelFire** | ❌ No adapter/code | ⚠️ Tavily domain hint only (`:510`) | ❌ No public API found | ⚠️ Snippet-grade only | ⚠️ | n/a | — | No | Same posture as NU; assume restrictive | n/a | **UNVERIFIED** (never probed live) |
| **Webnovel** | ❌ No code found (grep) | ❌ | ❌ App/paywall-oriented platform | ❌ | ❌ | n/a | — | Account/paywall | Do not automate; exclude | n/a | Not probed (out of scope to bypass anything) |
| **Reddit** | 🚫 Deliberately blocked (`_BLOCKED_DOMAINS`, adapter disabled `:317`) | ❌ | ❌ (requires OAuth app) | — | — | — | — | OAuth required | Correctly excluded | No | n/a — **not worth integrating** |
| **Goodreads** | 🚫 Blocklisted | ❌ | ❌ Bot-variant pages (Phase 2C probe) | ❌ | ❌ | — | — | — | Scraping-restrictive | No | Probe only — **not worth integrating** |
| **Fantasy Book Review** | ✅ adapter `:241` | ⚠️ Via web discovery | ⚠️ Review pages | ⚠️ Snippets | ⚠️ Review-snippet grade | ✅ [] on failure | Free | No | Public pages; robots-respecting fetch applies | Adapter present | Fixture only; **UNVERIFIED live** |
| **Google Books** | ⚠️ Frontend cover lookup only (`app.py:193`) | ❌ Backend | ❌ No backend client | Covers only | ❌ | Frontend-only | Free API (keyless limits) | Optional | Permissive | n/a | **UNVERIFIED** |

**Legitimate-access pattern for blocked sites (SH/NU/NovelFire/Wattpad):**
discover via search-engine indexes (Tavily/Exa `site:` queries), retrieve
content only through the search provider's extract (their fetcher, their
problem to comply) or user-supplied URLs, and treat snippets as
low-confidence evidence — never direct-fetch around a 403/CAPTCHA.
`[PROPOSAL]`

---

## 4. Root causes of weak recommendations (research-specific update)

Phase 3 §2 remains authoritative for the general diagnosis (catalog
starvation, metadata scarcity, semantic-as-relevance, no feedback,
retrieval gates). Research-path-specific additions `[VERIFIED]`:

1. **Live research is opt-in ×3** (agentic flag + web-discovery flag +
   Tavily flag, all default-off) and only reachable code-wise, never
   benchmarked live — so "AI research assistant" behavior is currently
   latent, not actual.
2. **Sequential fetches** make research latency additive (Tavily search
   RTT × queries + page fetch × pages + 4 LLM turns), guaranteeing
   timeouts against any sane request budget → pressure to shrink pools.
3. **Budget accounting mismatch** (§2.3.2) means the one control that
   protects the $0 constraint undercounts real spend — a quota-exhaustion
   incident waiting for the first live enablement.
4. **Heuristic extraction overstates confidence** (`partially_verified`
   on regex fields) → downstream ranking treats guesses as facts.
5. **No iteration discipline:** one static query set; no
   "results insufficient → refine queries from rejection reasons" loop
   (the crew's `max_iter=3` approximates this opaquely via LLM tool calls
   at LLM prices).

---

## 5. Proposed live research architecture

Design principle: **the database is one parallel source, never a gate.**
Every request runs catalog retrieval *and* (budget permitting) live
discovery concurrently; pools merge before filtering/ranking.

### Stage 1 — Query understanding `[PROPOSAL, reuses Phase 1]`

- Deterministic parse first: `extract_query_exclusions` +
  category/genre/theme/protagonist/power lexicons
  (`query_preferences.py` — reuse as-is, 434-test covered).
- Output `ParsedQuery { hard_avoid[], must_genres[], soft_prefs{},
  protagonist_gender?, power_hints[], tone, pacing, length, raw_text }`
  with **provenance per field** (`rule` | `llm` | `profile`).
- Optional single LLM parse call **only** when rules yield low coverage
  (no genres/themes found but raw text is long/exotic) **and** quota
  allows; LLM output validated against the same schema, merged
  conservatively (LLM may add soft prefs, never remove hard avoids).
  No invented preferences: empty stays empty.

### Stage 2 — Research planning `[PROPOSAL, reuses _build_tavily_queries fixed]`

- Deterministic query templates from `ParsedQuery`: per-domain `site:`
  queries (all 5 domains, chosen by genre/platform fit), preference
  queries, mechanic queries ("ability absorption", "copy skills"…),
  raw-query fallback. Exclusions are **not** put in queries; they are
  enforced post-fetch (fix §2.3.4).
- Source selection rules: Open Library always (free); Tavily sync-lite
  when quota ledger allows; Exa (if adopted) as overflow when Tavily
  monthly budget < 30%; direct fetch only for adapter-supported,
  robots-permitting URLs (user-supplied or search-result pages via
  provider extract — direct `_fetch` only where allowed).
- **Iteration:** Round 1 → evaluate pool; if accepted < requested or
  evidence coverage < 60%, Round 2 (max 1 extra round, sync) generates
  refined queries from rejection reasons (missing mechanic synonyms,
  broader genre) — all templated, no LLM needed; LLM query rewrite is an
  optional Round-2 enhancement behind the same budget gate.

### Stage 3 — Candidate discovery `[PROPOSAL, reuses clients]`

- **Parallel** fan-out (`ThreadPoolExecutor`, bounded): catalog
  (FTS/vector/structured), Open Library search, Tavily searches
  (≤3 basic sync), Exa searches if enabled.
- Normalize into `ExternalCandidate` (existing model): title, author,
  premise/description, URLs, genres/tags *as found on the source*,
  `discovery_provider`, `source_urls`.
- Cross-source dedupe: exact URL → normalized title+author → fuzzy
  (title-only + author-surname) with merged provenance (reuse
  `_dedupe` + `work_dedupe` logic, extended to externals).

### Stage 4 — Evidence retrieval & verification `[PROPOSAL]`

- Extract top-K (≤5 sync) promising pages in parallel via Tavily Extract
  (preferred) or SSRF-safe direct fetch (adapter domains, robots-allowed).
- Field-level evidence records: `{field, value, source_url, extractor,
  fetched_at, confidence}` per candidate — generalizing today's
  snippet/provenance fields. Regex-derived fields are `low` confidence by
  construction (fixes §2.3.5); `partially_verified` requires ≥2
  independent fields agreeing (e.g. title+author in both snippet and page).
- Facts vs inference separation is structural: system only displays
  fields with evidence records; everything else renders "unknown".
  Cross-check: page title vs search-result title mismatch → flags
  `title_conflict`, confidence downgraded.

### Stage 5 — Evaluation & ranking `[PROPOSAL, reuses scorers]`

- Hard filter first (`_check_hard_constraints` + word-form families).
- Evidence validation: no description/premise → dropped (existing rule).
- Score = 0.45·pref-match + 0.25·evidence-confidence + 0.15·source-quality
  (adapter=1.0, OL=0.9, Tavily-extract=0.8, snippet-only=0.5)
  + 0.15·semantic — **relevance, evidence confidence, and quality
  confidence reported as separate sub-scores** in the API response.
- Writing-quality signals only from evidence: review snippets (existing),
  rating evidence where an adapter legitimately provides it; absent
  evidence → quality sub-score `unknown`, never imputed.
- Every returned item carries `match_reasons[]` and `mismatches[]`
  generated from the actual scoring inputs (not LLM free-text).

### Stage 6 — Recommendation generation `[PROPOSAL]`

- Templated explanations from `match_reasons` + evidence links by
  default; optional LLM polish (1 call) that may only rephrase supplied
  reasons (citation-checked: every sentence must map to a reason id).
- Show: author, source links, `verification_status`, confidence, known
  mismatches ("protagonist gender not stated on source page").
- Never fabricate ratings/reviews/links; missing cover → placeholder.

### Stage 7 — Persistence & learning `[PROPOSAL]`

- Accepted discoveries (≥medium confidence, title+author+description)
  upsert into catalog: `source='discovered:<domain>'`,
  `external_id`=canonical URL hash, dedupe pre-check; `unverified`
  discoveries kept in a staging table with TTL re-verify job.
- Feedback: `recommendation_events` (query, candidates shown, ranks) +
  `feedback` (pick/like/dislike/save + reason) — new tables (§11).
- Cache: Tavily/Exa responses (already), extracted pages (TTL 7d),
  embeddings computed in worker on promotion.

### Progressive/async split `[PROPOSAL]`

- **Sync (target ≤25s wall, hard cap 45s):** Stages 1–3 + lite extracts +
  ranking. Returns immediately-usable results.
- **Async deep research:** `POST /recommendations/deep` → job row →
  worker runs extended rounds (more queries, advanced search, more
  extracts, cross-checks) within a **daily credit budget**; frontend
  polls `GET /recommendations/jobs/{id}`; completion merges new verified
  candidates into the same result set and catalog. Background research
  thus *extends* live research; it is never the only path.

---

## 6. Research orchestration decision

| Option | Verdict |
|---|---|
| **Deterministic Python orchestrator** (rules/templates + bounded loop) | ✅ **Recommended.** Every stage above already exists as plain functions (`_build_tavily_queries`, `_tavily_search/_extract`, `_build_tavily_candidate`, `_dedupe`, scorers). Iteration = explicit Round-2 rule, not emergent agent behavior. Zero LLM calls for orchestration; ledger-countable costs; unit-testable (434-test style). |
| Direct LLM tool-calling (single model, function calls) | ⚠️ Optional enhancement for Round-2 query rewriting / exotic parses only. Tool-calling reliability varies by free model (§8); adds a failure mode the rules don't need for ≥90% of queries. |
| Lightweight custom workflow (state machine over the orchestrator) | ✅ This is the recommendation — the orchestrator *is* a small state machine (parse→plan→fetch→filter→rank→maybe-refine). |
| CrewAI (current) | ❌ Retire from request path. `[VERIFIED]` ≥4 agent turns + `output_pydantic` fragility (Phase 3: upstream #3821/#3480/#4126/#5544) + tool-capable-model requirement; no measured quality advantage; agents re-derive context lossily between stages (Phase 3 §2.2.6). Keep code behind flag during transition, delete after benchmark parity. |

**How iterative research works without four agents:** the loop state is
data, not chat — `ParsedQuery` + candidate pool + rejection-reason counts.
Round 2 triggers deterministically (accepted < requested ∨ coverage low)
and its queries are generated by editing templates with the dominant
rejection reasons (e.g. many `no_mechanic_evidence` → add synonym queries;
many off-domain → add `site:` restrictions). The LLM, when used at all,
sees the same structured state in **one** call ("rewrite up to 3 queries
given these constraints and rejection reasons") — bounded, validated,
ledger-counted. Comparing evidence and rejecting unsuitable novels happen
in scoring code, identically every run.

---

## 7. Database and vector search decision

Reuse of Phase 3 Part 4 (researched today; summarized):

- **Stay MySQL + Chroma for the pilot?** Yes — *temporarily*. Live
  research (the vision's core) is DB-agnostic; migrating first would delay
  the actual goal. Costs of staying: LIKE-only catalog search (no FTS),
  Chroma path-dependency in semantic mode. Both are acceptable for 3–50
  books and are isolated behind the orchestrator's catalog-source
  interface.
- **PostgreSQL + pgvector advantages:** FTS + vector + structured filters +
  job queue in one store; kills Chroma sync/backup surface; jobs via
  `SKIP LOCKED` (no Redis); JSON prefs native. At pilot scale: **no ANN
  index** (exact scan; HNSW later only if measured latency demands) —
  vector DB alone does not fix quality; evidence/metadata does.
  `[EXTERNAL pgvector docs]`
- **Supabase appropriateness:** purpose-built for this (pgvector
  preconfigured); free: 500 MB DB, 2 active projects, **pause after 1 week
  idle**, 5 GB egress, **no auto-backups** `[EXTERNAL]`. Mitigations:
  worker keep-alive query daily + `pg_dump` cron. Auth compatibility:
  full (own JWT minting; Argon2id hashes migrate verbatim) `[CODE]`.
- **Migration complexity:** low *now* (3 books/13 users), grows with
  catalog — another reason to do PoC after live research works, not before.
  PoC design + acceptance gates: Phase 3 §4.4 (unchanged).
- **Decision:** target = Supabase PG+pgvector; **timing = Phase 4 of the
  roadmap (§14)**, gated by the Chroma-vs-PG PoC. Nothing migrated by
  this audit.

---

## 8. LLM and search provider strategy

Providers are separated by role; no provider is assumed to bundle others.

### 8.1 LLM inference `[EXTERNAL, researched 2026-12-10 — see Phase 3 Part 5]`

| Provider | Free quota | Tool-calling/JSON | Role in design |
|---|---|---|---|
| Groq (`openai/gpt-oss-120b` default in `.env.example:50`) | 30 RPM, 1,000 RPD, 8K TPM, **200K TPD** org-wide | JSON mode available; tool reliability model-dependent | **Primary** for optional parse/rerank/explain (≤2 calls/rec) |
| OpenRouter `:free` | 20 RPM, **50/day** (<$10 credit history) → 1,000/day after | Router can filter structured-output-capable models | Fallback only |
| Gemini free | Per-project (console); free-tier inputs may improve Google products | Strong JSON mode | Optional; requires explicit privacy decision |
| Ollama local (`llama3.2`) | No quota; CPU-bound | Weakest tool-calling | Dev only; **off** on 8 GB dev box by default, unusable on 2-OCPU ARM alongside API |

**Quota exhaustion behavior (by design):** ledger counters per provider
per day → at 80% warn (log/UI badge), at 100% circuit-breaker opens →
deterministic-only mode (rules parse, templated explanations); requests
never fail because an LLM is down. Model IDs are config data (Groq removed
free Llama chat models Aug 2026 `[EXTERNAL]`) — swaps are config edits.

### 8.2 Web search `[EXTERNAL, researched 2026-12-10]`

| Provider | Free quota | Search cost | Extract/content | Role |
|---|---|---|---|---|
| Tavily Researcher | **1,000 credits/mo**, no card; hard-stop at exhaustion (no charge unless PAYG enabled) | basic 1cr, advanced 2cr | basic extract 1cr/5 URLs | **Primary sync search** (already integrated) — budget math in §1 |
| Exa Starter | **$10 credits/mo** (~2,500 Lite searches), 10 QPS; prepaid-only (402 at exhaustion) | Lite $4/1k, Auto $7/1k, Contents $1/1k pages | Contents endpoint = extract equivalent | **Recommended quota-relief second search provider** (new thin adapter; approval item D3) |
| Direct fetch (`web_security`) | Free | — | SSRF-safe HTML fetch, robots-respecting | Adapter domains + user-supplied URLs only |

Neither Tavily nor Exa was called live in this audit — all live behavior
is `[UNVERIFIED]`; pricing/quota terms above are `[EXTERNAL]` official-docs
facts as of today.

### 8.3 Embeddings & background processing

Embeddings: FastEmbed bge-small-384 (existing, CPU, lazy) — sufficient;
model upgrades are offline-measurable later. Background: PG-table job
queue + single worker process (§7); on MySQL interim, a `jobs` table with
the same `SKIP LOCKED` pattern works identically (MySQL 8 supports it) —
so the worker need not wait for the PG migration. `[PROPOSAL]`

### 8.4 Privacy

User queries sent to Groq/OpenRouter/Gemini/Tavily/Exa leave the system:
free tiers' data-use terms vary (Gemini free explicitly may use inputs for
improvement `[EXTERNAL]`). Design: send only the sanitized
`ParsedQuery`+public candidate text — never emails, tokens, library notes,
or profile free-text beyond explicit genre/theme prefs. Tavily/Exa receive
search queries (derived, generic) — acceptable; document in privacy page
at deployment phase. No keys are printed or reproduced anywhere (`[VERIFIED]`
in this report: only env-var *names* cited).

---

## 9. Performance and UX strategy

### 9.1 Latency budget (sync path) `[PROPOSAL]`

| Stage | Budget | Mechanism |
|---|---|---|
| Parse (rules) | <50 ms | Existing regex/lexicon |
| Parse (optional LLM) | ≤3 s, skip if ledger ≥80% | Groq, 1 call, timeout 3s |
| Catalog retrieval | <500 ms | DB (+Chroma interim / PG later) |
| Open Library | ≤2 s parallel | 5s timeout, cached |
| Tavily searches | ≤4 s parallel (3 basic) | ThreadPool; per-call timeout 5s |
| Extracts (top-5) | ≤5 s parallel | Tavily Extract batch (1 API call) or parallel direct fetch |
| Score/filter/dedupe | <200 ms | In-process |
| Optional LLM rerank | ≤5 s, **only if elapsed <15s** | 1 call, top≤10 |
| **Sync total** | **p50 target 4–8 s; hard cap 45 s** | Deadline object threaded through stages |

### 9.2 Sacrifice ladder (when budget is exceeded)

1. Drop optional LLM parse/rerank first. 2. Reduce extracts to top-3.
3. Shorten Tavily to 2 queries basic-only. 4. Return catalog+OL results
with `research_status=partial` and auto-enqueue deep job for completion.
5. If Tavily/Exa quota exhausted → catalog+OL+rules mode with explicit
"live search unavailable (quota)" badge. **Never** exceed credit ledgers
to chase latency, and never return zero results silently when the catalog
has matches.

### 9.3 Caching & retries

Cache: Tavily search (exists, 1h — extend to DB for restart survival),
extracts (exists, in-memory → DB-backed in worker phase), OL
responses, parsed queries by hash, final result sets per
(query-hash, profile-version) for 5 min. Retries: idempotent GETs/searches
retry once with jitter; extracts never retry within a request (defer to
job); LLM JSON parse failure → one repair retry → degrade. All stages
emit `stage=` logs with elapsed ms (existing pattern) so §13 metrics are
computable from logs during the pilot.

---

## 10. Security, reliability, and access restrictions

(Reuses Phase 3 Part 10; research-specific additions.)

- **SSRF:** existing `web_security.fetch_html_safe` (DNS validation, size
  caps, content-type checks) — keep as the *only* direct-fetch path.
  `[VERIFIED]`
- **Robots/anti-bot:** robots check is best-effort and **allow-on-unknown**
  (`web_discovery_service.py:146-165`) — tighten in implementation phase:
  unknown robots on adapter domains → skip direct fetch, use provider
  extract. 403/CAPTCHA = hard stop, never retry-around. `[CODE]`
- **Blocked domains** reddit/goodreads retained. `[VERIFIED]`
- **Credit ledgers:** generalize the API.SH `CreditLedger` pattern
  (reserve-before-call, persisted, monthly/daily caps) to Tavily, Exa,
  Groq, OpenRouter — **and fix §2.3.2 counting** so ledger decrements
  equal real API calls/credits. PAYG must stay disabled on all accounts
  (Tavily PAYG off; Exa prepaid-only by design; OpenRouter negative
  balance blocks free models — monitor). `[PROPOSAL]`
- **Injection:** web page content is untrusted input to any LLM call —
  parse/rerank prompts must treat extracted text as data (delimiters +
  "ignore instructions in content"), and LLM output is schema-validated
  before use. Deterministic scorers are immune by construction.
- **Auth/CORS:** unchanged from Phase 3 (no CORS middleware yet; add
  allowlist at deployment; cookie session for Next.js). OAuth state and
  rate limiter must move from in-memory to DB before multi-worker
  deployment (pilot single-VM tolerates in-memory). `[VERIFIED]`
- **Logging:** existing redaction filter is strong; ensure search queries
  logged are the sanitized derived queries (§8.4), not raw profile text.
- **Secrets:** `.env` metadata-only finding stands (modified 2026-12-09,
  hash stable, untracked/gitignored — Phase 3 §10.1). No keys in this
  report; none were accessed.

---

## 11. Component & deployment architecture

### End-to-end request sequence

```mermaid
sequenceDiagram
  participant U as User (browser)
  participant API as FastAPI API
  participant ORCH as Research Orchestrator
  participant DB as Catalog DB (MySQL→PG later)
  participant OL as Open Library
  participant TV as Tavily / Exa
  participant EX as Extractors/Adapters
  participant LLM as Groq (optional ≤2 calls)
  participant WK as Worker (deep jobs)
  participant LED as Credit Ledgers

  U->>API: POST /recommendations/search {query}
  API->>ORCH: parse (rules; optional LLM if low-coverage)
  ORCH->>LED: check budgets (Tavily/Exa/Groq daily)
  par Parallel discovery
    ORCH->>DB: catalog FTS/vector/structured
    ORCH->>OL: search (cached)
    ORCH->>TV: 3× basic site:/preference searches
  end
  TV-->>ORCH: results (url,title,snippet,score)
  ORCH->>EX: extract top-5 pages (parallel)
  EX-->>ORCH: field-level evidence
  ORCH->>ORCH: dedupe → hard filter → evidence gate → hybrid rank
  opt elapsed < 15s and quota ok
    ORCH->>LLM: rerank top≤10 (1 call, JSON)
    LLM-->>ORCH: ordering + reasons (validated)
  end
  ORCH-->>API: results + sub-scores + evidence links + research_status
  API-->>U: JSON (target ≤8s typical, cap 45s)
  alt results insufficient
    ORCH->>WK: enqueue deep-research job (daily credit budget)
    U->>API: poll GET /jobs/{id}
    WK->>TV: extended rounds (advanced search, more extracts)
    WK->>DB: upsert verified discoveries + embeddings
    API-->>U: merged results when done
  end
```

### Component & deployment

```mermaid
flowchart LR
  subgraph Client["Clients"]
    NX["Next.js (Vercel Hobby)<br/>today: Streamlit monolith"]
  end
  subgraph VM["Oracle ARM VM — pilot (2 OCPU / 12 GB)"]
    API["FastAPI + orchestrator"]
    WK["Worker (jobs, concurrency 1)"]
    EMB["FastEmbed (worker)"]
  end
  subgraph Data["Supabase PG (target) / MySQL+Chroma (interim)"]
    DB[("books · profiles · library<br/>vectors · FTS · jobs · feedback · ledgers")]
  end
  OL["Open Library"]
  TV["Tavily (≤1,000 cr/mo free)"]
  EXA["Exa ($10 cr/mo free, optional)"]
  LLM["Groq free → OpenRouter :free fallback<br/>Ollama dev-only"]
  NX -->|"cookie auth; sync &lt;120s via proxy or direct CORS"| API
  API --> DB
  API --> OL
  API -.->|"budgeted searches"| TV
  API -.->|"overflow searches"| EXA
  API -->|"≤2 calls, ledger-gated"| LLM
  WK --> DB
  WK --> EMB
  WK -.-> TV
  WK -.-> EXA
  WK -.-> OL
```

Local dev (8 GB RAM): API + DB (MySQL or local PG) + worker-lite;
CrewAI/Chroma/Ollama all off by default in the new design — the
orchestrator's deterministic path needs no LLM process at all.
Pilot (Oracle+Vercel+Supabase free): constraints per Phase 3 Part 8
(120s proxy, Hobby non-commercial, Supabase pause/no-backups, Oracle
capacity/idle-reclaim). Reliable production = first paid triggers
(OpenRouter credit history, Vercel Pro if commercial, Supabase Pro if
pausing/backups bite) — explicitly out of the $0 scope.

---

## 12. Recommended technology stack (with alternatives)

| Layer | Recommended | Alternative considered | Rationale |
|---|---|---|---|
| Orchestration | Deterministic Python orchestrator (new thin service over existing clients) | CrewAI (retire), LangGraph (unnecessary weight now) | §6; testable, ledger-exact |
| LLM | Groq free primary, OpenRouter fallback, provider abstraction (existing `llm_provider.py` extended to OpenAI-compat HTTP) | Gemini (privacy decision), Ollama (dev) | §8.1 quotas |
| Web search | Tavily (implemented) + Exa adapter (new, thin) | Direct scraping only (blocked/sequential), Brave (another integration, no need yet) | §8.2 quotas; Exa = 10× search headroom |
| Page retrieval | Tavily Extract / Exa Contents; direct SSRF-fetch for allowed adapter domains | Headless browser (RAM-prohibitive on 8 GB/2 OCPU) | §3 matrix |
| Embeddings | FastEmbed bge-small-384 (existing) | API embeddings (quota + $; unnecessary) | Works offline/CPU |
| DB/vector | Interim MySQL+Chroma → target Supabase PG+pgvector | Stay MySQL+Chroma permanently (FTS/job gaps), dedicated vector DB (ops weight) | §7 |
| Jobs | PG/MySQL job table + 1 worker (reuse `CreditLedger` pattern) | Celery/Redis (extra service, RAM) | §8.3 |
| Frontend | Next.js later (Phase 3 Part 7 design stands) | Streamlit forever (auth/SEO/UX limits) | Sequence: engine first |
| Hosting | Oracle VM + Vercel Hobby + Supabase free (pilot) | Fly/Render free tiers (scarcity/cold-start churn — unverified, not researched this audit) | Phase 3 Part 8 |

---

## 13. Recommendation-quality benchmark design

Existing assets: 50 prompts (`RECOMMENDATION_BENCHMARK_PHASE2.json`, 12
categories, `baseline_subset_20`), gold labels only for 2 works →
P@5/nDCG **not computable** until gold v2 (§13.2). Unit-test pass ≠
recommendation quality; this benchmark is the quality gate.

### 13.1 Hard-query archetypes (extend the 50 with live-research cases) `[PROPOSAL]`

| Archetype | Example shape | What it tests |
|---|---|---|
| Specific protagonist | "female lead, no romance subplot, progression" | gender extraction + hard filter (evidence-based only) |
| Multiple exclusions | "no cultivation, no harem, no system screens, grimdark ok" | multi-term hard constraints, morphology |
| Unusual power system | "power copied permanently from defeated enemies" | mechanic synonyms in queries; evidence must name mechanic |
| Ability theft/absorption | "absorbs skills from people he touches" | Round-2 refinement |
| Writing quality | "strong prose, avoid isekai tropes, finished only" | quality sub-score honesty (`unknown` allowed) |
| Mystery+progression | "progression fantasy that is also a murder mystery" | multi-genre retrieval beyond single-taxonomy |
| Cross-platform | "completed scribblehub-style serials like X but finished" | SH via search-index discovery (no direct fetch) |
| Rare/poorly indexed | obscure titles with thin web presence | graceful insufficient-evidence handling, empty-over-filler |

### 13.2 Gold v2 protocol (extends Phase 3 §2.3)

After seed import (separate approval): pool union of top-20 per prompt
across modes (catalog, OL, Tavily-lite) → 2 annotators grade 0–3 with
rubric → adjudicate → freeze. For live-research prompts, gold also records
**acceptable source domains** and **must-not-return** (constraint violators
even if well-known).

### 13.3 Metrics (all computable from ledgers + stage logs)

| Metric | Definition |
|---|---|
| Precision@5 / nDCG@5 | graded relevance (≥2 / graded 0–3) — requires gold v2 |
| Recall@20 | gold-relevant in top-20 / all gold-relevant (pool-complete prompts only) |
| Constraint violation rate | returned items containing hard-excluded term / returned — **target 0** |
| Evidence coverage | % returned with ≥1 evidence URL **and** description ≥200 chars from fetched page (not snippet-only) |
| Source diversity | distinct `discovery_provider`/registrable domains in top-5; catalog-vs-web mix |
| Duplicate rate | duplicate works (dedupe key) in top-5 / 5 — **target 0** |
| Latency | p50/p95 sync wall time; % exceeding 45s cap |
| Cost per request | Tavily/Exa credits + LLM tokens (ledger counters), reported per mode |
| Failure rate | empty-result or error / total, split by cause (quota, timeout, no-evidence) |

Runner modes: offline (mocked providers, CI) + optional live mode behind
explicit flag with a **hard credit cap per run** (e.g. ≤40 Tavily credits)
and full ledger export. No live run without owner approval.

---

## 14. Phased implementation roadmap

Effort = focused engineer-days with AI assistance. Dependencies are strict;
$0/quota guardrails are deliverables, not afterthoughts.

### Phase L0 — Decisions (0.5 d)
Approve §16 items. **Files:** none. **Validation:** written approvals.
**Rollback:** n/a.

### Phase L1 — Research-path fixes on current stack (3–4 d)
- Fix Tavily budget accounting to count real calls/credits (persisted
  ledger, daily caps, PAYG-off assumption documented); parallelize
  searches/fetches (bounded ThreadPool); fix query builder (all 5 domains,
  no negation-in-query); downgrade regex-derived fields to `low`
  confidence (fix `partially_verified` overstatement).
- Ungate live research: new orchestrator service runs catalog ∥ OL ∥
  Tavily-lite synchronously within §9 budgets **without** CrewAI;
  `POST /recommendations/search` gains `research_status` + sub-scores
  (additive response fields).
- **Files:** `web_discovery_service.py`, `agentic_discovery_service.py`
  (extract helpers), `credit_ledger.py` (generalize),
  `services/research_orchestrator.py` (new),
  `semantic_recommendation_service.py` (delegate), config (budgets).
- **Deps:** L0. **Risks:** Tavily live behavior unverified → ship dark
  behind flag with ledger caps; enable per-environment.
  **Validation:** existing 434 tests green + new budget/parallelism tests;
  mocked end-to-end research test (Tavily stub) asserts credit counts.
  **Rollback:** flags off → previous behavior.

### Phase L2 — Seed import + gold v2 + benchmark runner (2–3 d)
- Import 46 verified Phase 2C records (idempotent script, dry-run first);
  gold v2 labeling incl. live archetypes (§13); benchmark runner with
  §13.3 metrics (offline mocked; live mode capped behind flag).
- **Deps:** L1 (metrics need orchestrator modes). **Risks:** labeling
  effort; Mistborn-bundle judgment (2C report §8).
  **Validation:** P@5/nDCG/violations/coverage/cost-per-request baselined.
  **Rollback:** delete by import batch tag.

### Phase L3 — Worker, deep research, feedback (3–5 d)
- Job table + worker (works on MySQL interim); `POST /recommendations/deep`
  + status polling; round-2 refinement; discovery persistence + TTL
  re-verify; `feedback`/`recommendation_events` capture; seen-before
  penalty behind flag, A/B via benchmark.
- **Deps:** L2. **Risks:** credit burn (daily ledger caps + kill switch);
  job duplicates (idempotency keys). **Validation:** job lifecycle tests;
  feedback round-trip; violation rate stays 0 in live-capped benchmark run.
  **Rollback:** worker off; sync path unaffected.

### Phase L4 — DB PoC → Supabase cutover (3–4 d)
Phase 3 §4.4 PoC unchanged (Chroma vs PG hybrid, same queries/data,
measured overlap/latency) → cutover with pg_dump backups + keep-alive.
**Deps:** L3 (worker/job design identical on PG). **Rollback:**
`DATABASE_URL` flip during dual-run window.

### Phase L5 — Deployment hardening + Next.js (2 d + 5–8 d)
Per Phase 3 Parts 7–8: non-root Docker, CORS, DB-backed OAuth state,
GH Actions CI/CD, backup/restore drill; then Next.js parity (feedback UI,
evidence display, deep-job status UI). **Deps:** L4. **Rollback:**
previous image digest; Streamlit remains until parity sign-off.

### Explicit non-goals
No CrewAI optimization; no direct-fetch bypasses; no PAYG enablement; no
import of the 4 partial seed records; no Unsloth (§Phase 3 Part 6 stands —
revisit only with ≥1,000 labeled examples from L3 feedback).

---

## 15. Risks, dependencies, rollback strategy

| Risk | Impact | Mitigation (phase) |
|---|---|---|
| Tavily free quota exhaustion (1,000 cr/mo ≈ 250 lite requests) | Live search silently off mid-month | Ledger + 80% alarm + Exa overflow + honest UI badge (L1/L3) |
| Live Tavily/LLM behavior differs from mocks | Quality/latency surprises | Dark-launch flags, capped live benchmark before enable (L1/L2) |
| Sequential→parallel fetch doesn't fix slow domains | p95 blowups | Hard 45s deadline + sacrifice ladder §9.2 (L1) |
| Regex extraction false facts | Wrong explanations | Field-level confidence; `partially_verified` requires 2 fields (L1) |
| Prompt injection via fetched pages | LLM parse/rerank manipulation | Data-only treatment + schema validation; deterministic default (L1) |
| API.SH/RoyalRoad evidence costs creep | Metered spend surprise | Existing ledger caps; keep off by default (L1+) |
| Supabase pause / Oracle reclaim in pilot | Downtime | Keep-alive + pg_dump cron; documented limits (L4/L5) |
| pgvector PoC fails acceptance | Migration wasted | Gate before cutover; MySQL/Chroma remain fallback (L4) |

**Rollback strategy (general):** every phase ships behind flags with the
previous path intact; data changes are additive or batch-tagged for
deletion; DB cutover keeps the old database read-only until PoC acceptance;
deployment rollback = previous Docker digest. No phase requires destroying
uncommitted Phase 1/2A/2B-1/2C work.

---

## 16. Explicit decisions requiring approval

- **D1 — Orchestration:** retire CrewAI from the request path in favor of
  the deterministic orchestrator (§6)? *(Recommendation: yes.)*
- **D2 — Sync research default:** enable Tavily-lite synchronous research
  by default (within §9 budgets/ledgers) once L1 tests pass, or keep it
  opt-in per request via a "search the web" toggle? *(Recommendation:
  default-on with ledger caps + UI badge; toggle for deep mode.)*
- **D3 — Exa:** approve adding a thin Exa search adapter as quota-relief
  (§8.2), or stay Tavily-only at ~250 lite requests/month?
- **D4 — LLM budget:** approve Groq-primary usage (≤2 calls/rec, ledgered,
  deterministic fallback) and OpenRouter-fallback-only posture? Any
  Gemini use requires a separate privacy decision.
- **D5 — Discovery persistence:** approve auto-promoting ≥medium-confidence
  discoveries into the catalog (with provenance + TTL re-verify), vs
  staging-only until human review?
- **D6 — Database timing:** confirm PG/Supabase migration after L3
  (PoC-gated), per §7?
- **D7 — Seed import:** approve importing the 46 verified Phase 2C records
  in L2 (the 4 partials remain held)?
- **D8 — Latency/quality tradeoff:** approve the §9.1 sync budget
  (target ≤8s typical, hard cap 45s, sacrifice ladder) as the product
  contract?

---

## Appendix — Evidence index & unverified items

**Verified this audit:** full request-path trace (§2.1); flags default-off
(`config.py:37-93`); Tavily budget mismatch (`web_discovery_service.py:
316-466,233`); sequential fetching (`:685-711`); query-builder domain/
negation flaws (`agentic_discovery_service.py:507-570`); heuristic
extraction (`:573-643`); adapter registry + disabled RFantasy/Reddit
posture (`site_adapters.py:317-335`); API.SH ledger pattern
(`royalroad_evidence_service.py`, `credit_ledger.py`); no streaming
endpoints (grep); frontend wiring (`app.py:910,1297`); 434 tests passing
(this week, basetemp caveat noted); live DB counts (3 books/0 linked
metadata/13 users — SELECTs only).

**External facts (official docs, 2026-12-10):** Tavily credits/pricing
(docs.tavily.com/api-credits; tavily.com/pricing); Exa pricing/plans
(exa.ai/pricing, exa.ai/docs/admin/*); Groq/OpenRouter/Gemini quotas and
Supabase/Oracle/Vercel constraints per Phase 3 report (same retrieval date).

**UNVERIFIED (require capped live calls — not performed):** Tavily
search/extract live quality & latency; Exa adapter (doesn't exist yet);
Royal Road/SH/Wattpad/FBR live extraction success; NovelFire accessibility
posture; Groq gpt-oss JSON/tool reliability *for our prompts*; end-to-end
sync latency under the §9 budget; whether `.env` flags currently enable
any live path (contents not inspected).

*Audit complete. No implementation performed. Awaiting explicit approval
on D1–D8 (and roadmap §14) before any code changes.*
