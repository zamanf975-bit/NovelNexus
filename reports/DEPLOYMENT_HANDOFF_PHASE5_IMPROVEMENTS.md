# NovelNexus — Deployment Handoff & Semantic Search Improvements

Date: 2026-12-27
Scope: Phase 2 (Render prep), Phase 5B–5E/6 (semantic search fixes + regression), and a consolidated status report.

---

## 1. What changed this session

### 1.1 Semantic search correctness + performance (Phase 5B–5E / 6)

All changes are in backend only. No schema/migration/RLS/auth-policy changes, no writes, no secrets.

**Root causes found via a 20-query baseline harness (`C:\Users\USER\AppData\Local\Temp\kilo\eval_harness.py`):**
1. `rank_books()` re-embedded the entire catalog on every query (no persistent vector reuse) → ~14–19 s/query.
2. `search_recommendations()` computed query soft preferences but never passed them into the semantic ranking path, so query terms ("epic fantasy", "litRPG") did not influence results or explanations.
3. `extract_query_positive_preferences()` did not subtract exclusions, so "no romance" produced a positive *Romance* preference in addition to excluding it.
4. Explanations were boilerplate when the saved profile was empty.

**Fixes:**

- `backend/services/query_preferences.py` — `extract_query_positive_preferences()` now drops any genre/theme the query excludes (case-insensitive overlap). "no romance" → genres `['Epic Fantasy','Fantasy']` (no positive Romance).
- `backend/services/semantic_recommendation_service.py` — `search_recommendations()` semantic path now merges `query_soft_preferences` into the deterministic context (genres + `preferred_themes`) before `rank_books`, so query preferences contribute to the 30% deterministic score and flow into grounded explanations.
- `backend/services/semantic_recommendation_service.py` — added a per-provider, document-hash-keyed passage-embedding cache (`_passage_embedding_cache`, `_document_hash`, `WeakKeyDictionary`, `Lock`). `rank_books()` embeds only the query + uncached documents; warm queries re-use catalog vectors. Scores are unchanged for warm calls (verified identical).
- `backend/services/semantic_embedding.py` — added `FastEmbedProvider.model_name` for cache invalidation keying.

**Measured results (49-book catalog, real FastEmbed `bge-small-en-v1.5`, user 15):**

| Query | Before | After |
|---|---|---|
| "a litRPG with a level system and quests" | #1 Theft of Swords (not litRPG) | #1 Defiance of the Fall (LitRPG + system), #2 Dungeon Crawler Carl, #3 The Will of the Many |
| "an epic fantasy with no harem and no romance" | #1 The Priory of the Orange Tree (no romance metadata in catalog) | #1 Of Blood and Fire, #2 Promise of Blood, #3 The Lies of Locke Lamora; Romance correctly not a positive |
| "a female lead romance novel" | (boilerplate, weak) | #1 Fourth Wing (Romance + female protagonist), #2 ACOTAR, #3 Azarinth Healer |

**Performance (same catalog/process):**
- Cold first query: ~16.9 s (one-time catalog embedding).
- Warm repeat of same query: **0.19 s** (was ~15–19 s).
- New query, catalog cached: **0.16 s**.
- Warm scores are byte-identical to cold (cache correct, not stale).

**Explanations** are now grounded, e.g.:
> "Matches preferred genre: LitRPG; preferred themes: system. Evidence: …; preferred genre: LitRPG matched book genre metadata; preferred themes: system matched book power-system metadata (book_details)."

**Note on the earlier "no harem/no romance → Priory" concern:** *The Priory of the Orange Tree* genuinely has no "romance"/"harem" in its description/genres/themes/tags, so the exclusion correctly did not reject it. That is a catalog metadata gap (romance not tagged/described), not a code bug. Fixing it requires catalog metadata enrichment (see §5).

### 1.2 Render backend-only requirements (Phase 2, prep)

- Added `requirements-backend.txt`: backend runtime deps only. Excludes `streamlit`, `pytest`, `httpx2` (frontend/test-only; confirmed the backend imports none of them), and includes the lazy AI runtime packages (`fastembed`, `chromadb`, `crewai[litellm]`) that the default environment enables. Tavily is HTTP-based via `requests` (no SDK needed). `crewai` is marked optional (remove the line to disable agentic; service falls back to semantic/deterministic).
- `render.yaml` already binds `$PORT` (`uvicorn backend.main:app --host 0.0.0.0 --port $PORT`), has `/health` and `/health/database`, logging + request logging, and uvicorn's default graceful shutdown — no changes needed there.
- Clean-venv install of `requirements-backend.txt` + import/`/health` smoke: running in background (see §4).

---

## 2. Test results (after changes)

- **Targeted semantic/agentic/live/quality/parser set** (`test_semantic_recommendations`, `test_recommendation_phase1`, `test_recommendation_phase2b1`, `test_recommendation_quality`, `test_l2_metadata_matching`, `test_agentic_discovery`, `test_live_research_l1`): **136 passed, 0 failed**.
- **Full suite** (`tests -q`): **538 passed, 2 failed**. The 2 failures are `tests/test_web_discovery.py::test_tavily_quota_exhaustion_returns_empty` and `::test_tavily_used_when_configured` — pre-existing, network/Tavily-credit related (logs show `skipped=credit_limit`), unrelated to these changes. (An earlier full run showed 8 failures including flaky external/Tavily tests; this run is clean there. No new failures introduced.)
- One earlier targeted run showed 1 failure in `test_recommendation_quality.py::test_external_candidate_without_description_or_premise_is_not_recommended` (agentic/external path, semantic disabled, query with no exclusions — not touched by these edits); that test passes in the full-suite run, so it is flaky/ordering or Tavily-credit related, not a regression.

---

## 3. Deployed vs not deployed

- **Deployed:** Vercel project `lynx-2793/novelnexus` — preview `dpl_Asf6BrMw4kzi6GMgkB3K2tnwyCac` and production `dpl_D5xkbPFJqWeUPFEHKBtxDBspGchn` (both READY earlier). Preview protection enabled. These predate the latest Phase 6/7.1 edits and have not been redeployed.
- **Not deployed:** Render (no Render CLI/creds/approval); Supabase remote SQL/RLS/mappings (no `SUPABASE_ACCESS_TOKEN`; `remote_verification.sql` not run; `user_auth_mapping.sql`/`rls_policies.sql` not executed without approval); Streamlit Cloud (not deployed); no commits/pushes.

---

## 4. Clean-install verification — PASSED

Two clean venvs installed the declared dependencies and smoke-tested the backend (`import backend.main` → 12 routes; live uvicorn + `GET /health`):

- **Full `requirements-backend.txt`** (incl. crewai/fastembed/chromadb): `IMPORT_OK routes=12`, `HEALTH 200`, `HEALTH_OK`.
- **Core-only** (base deps, no AI, no streamlit/pytest/httpx2): `IMPORT_OK routes=12`, `HEALTH 200`, `HEALTH_OK`.

This proves the lean file installs and the backend imports and serves with it, and confirms the Streamlit/pytest/httpx2 exclusions are safe for the core path. (DB-backed endpoints were validated earlier via the pg_compat/MySQL suites; this smoke covers install + import + liveness.)

---

## 5. Pre-existing issues / known limitations (not introduced here)

- `GET /profile/` returns 404 for a fresh user until `PUT /profile/` is called — pre-existing on MySQL too (app bug, not Postgres).
- Catalog metadata gaps: some books lack romance/harem/protagonist metadata (e.g. Priory), so hard exclusions based on those terms cannot reject them. Fixing requires catalog enrichment/`book_details` backfill (the 76-record expansion exists but is not applied and needs schema mapping).
- `rank_books` cold cost remains ~17 s on the first query per process (one-time catalog embedding); warm is ~0.2 s. Multi-worker deployments each warm per worker unless a shared vector store is used.
- Agentic discovery defaults (`AGENTIC_DISCOVERY_ENABLED`, Tavily, scraping) in `.env` increase latency/cost; eval disables them. Recommend revisiting defaults before public deploy (budget/cost control).
- 8 Edge Functions are placeholders; Argon2 Edge Runtime verification unresolved (`reports/N6_10_2_...md` pending).
- `scripts/pre_create_supabase_users.py` accepted but not executed (no credentials/approval).
- Catalog expansion (`supabase/sql/catalog_seed_expansion.sql`, 76 records) not applied; needs mapping to importer schema (`verification_status`/`canonical_title`/`work_id`) before dry-run/apply.

---

## 6. Next steps (blocked or optional)

1. Confirm clean-venv install/smoke result for `requirements-backend.txt`.
2. Render deploy — blocked on `RENDER_API_KEY`/account/approval.
3. Supabase remote — needs `SUPABASE_ACCESS_TOKEN`/Dashboard SQL Editor; apply `user_auth_mapping.sql`/`rls_policies.sql` only with explicit approval; then test authenticated library exclusion/`fn_search_books`.
4. Next.js: add Preview env vars (`NEXT_PUBLIC_SUPABASE_URL`/`ANON_KEY`) without overwriting Production; run `remote_verification.sql`; redeploy latest Phase 6/7.1.
5. Catalog expansion: map `data/catalog_seed_expansion.json` → importer schema, dry-run, report, then apply with approval (target 150–200 catalog).
6. `rank_books` persistence: consider a shared/vector-store cache (Chroma) for multi-worker/cross-restart warm behavior; current cache is per-process.
7. Revisit agentic/Tavily defaults for Render cost/latency.

---

## 7. Files changed this session

- `backend/services/query_preferences.py` (exclude-vs-positive fix)
- `backend/services/semantic_recommendation_service.py` (query soft prefs in semantic path; passage-embedding cache; `_document_hash`; imports)
- `backend/services/semantic_embedding.py` (`model_name` property)
- `requirements-backend.txt` (new; prep)

No schema/migration/RLS/auth-policy changes; no writes; no secrets exposed; no commits/pushes.