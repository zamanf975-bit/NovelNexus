# NovelNexus Deployment Handoff — Current State (2026-12-27)

## Completed this session
- **Hybrid search** (`backend/services/semantic_recommendation_service.py`): added optional `lexical_weight` param (default `0.0`) to `rank_books`; default produces byte-identical results to the 0.7 semantic + 0.3 deterministic blend (exact-score unit tests still pass: scores 70 / 40). `lexical_weight>0` blends in a dependency-free term-containment lexical score for ability-acquisition terms (steal/kill/absorb/drain/inherit) without per-search LLM. Added idempotent `reindex_embeddings()` with a persistent JSON content-hash manifest that warms the passage cache (verified: run1 inserts 2, run2 reuses 2, embed calls 2→0).
- **20-query eval on 125-book MySQL catalog**: all 20 queries succeeded (`mode=semantic`); cold first query 50.82s (catalog embed), warm queries 0.3–0.6s. No errors.
- **Supabase SQL package** (`supabase/sql/catalog_seed_expansion.sql`): regenerated from `data/catalog_seed_expansion_importable.json` (76 books). Now includes `book_details` (previously missing), uses `ON CONFLICT DO NOTHING` everywhere, `setval` for `books_id_seq` to avoid PK collisions, robust `external_id` junction lookups. **Validated on scratch Postgres (5433):** run 1 added 76 books + 76 details + vocab/junctions (books 48→124); run 2 added 0 rows (fully idempotent, non-overwrite). **Not applied to remote Supabase** — awaits explicit approval + Dashboard SQL Editor execution.
- **D2 agentic defaults confirmed safe**: `backend/core/config.py` defaults all agentic/Tavily/web-discovery/live-research flags to `False`; `.env.example` matches; actual `.env` only sets MySQL + `PG_USER`. The ~141s/search only occurs when agentic is explicitly enabled. The "evaluation-count ValueError" (`agentic_discovery_service.py:1768`) is caught + fallen back to deterministic at `search_recommendations.py:308-322` (logs exception type only). No code change needed for Render safety.
- **D1 offset fix verified**: `backend/api/books.py:118-138` `offset` param works (`/books/?limit=20&offset=40` returns different books than offset=0). Verified after restart on 125 books.
- **Regression tests**: `test_l2_seed_import` + `test_recommendations` + `test_semantic_recommendations` + `test_l2_metadata_matching` = 74 passed, 0 failed.
- **Streamlit smoke test**: `streamlit run frontend/app.py` headless on :8599 boots, serves HTTP 200 HTML, connects to backend :8000. (Stopped after test.)
- Root `requirements.txt` already works for Streamlit (verified in clean `nn_cloud_env`: streamlit 1.69.0, AppTest sweep 0 exceptions/0 warnings/0 failures across 7 pages).

## Current service state
- **Backend (FastAPI + MySQL dev)**: `DB_BACKEND=mysql` default; 125 books in local MySQL `:3306/novelnexus_db`. PG adapter (`database_postgres.py`, alembic `0005_book_details`) validated E2E on scratch PG `:5433` earlier. Not currently running.
- **Streamlit**: `frontend/app.py` (1646 lines, width migration done, sys.path bootstrap). Boot smoke-tested OK against local backend.
- **Next.js**: `frontend-next/` build + typecheck + 29 tests pass. Production deploy `https://novelnexus-alpha.vercel.app` READY; preview `https://novelnexus-evr90boig-lynx-2793.vercel.app` READY (preview protection on, anon→302, prod→200). Git integration not installed (no commits/pushes).
- **Supabase**: remote project `fmeypwatcbarpselnsed` linked (WSL CLI), 13 tables, no `user_auth_mapping` remotely → authenticated library exclusion & `fn_search_books` blocked until mapping applied. `user_auth_mapping.sql`, `rls_policies.sql`, `rpc_functions.sql`, `remote_verification.sql` prepped (not applied).

## Remaining next steps (priority order)
1. **Supabase SQL package** — present `supabase/sql/catalog_seed_expansion.sql` for approval; apply via Supabase Dashboard SQL Editor (manual, no creds available). Also apply `user_auth_mapping.sql`/`rls_policies.sql`/`rpc_functions.sql` only with explicit approval. Then run `remote_verification.sql` and test authenticated library exclusion/`fn_search_books`.
2. **Next.js live verification** — add Preview env vars `NEXT_PUBLIC_SUPABASE_URL` + `NEXT_PUBLIC_SUPABASE_ANON_KEY` (without overwriting Production) via `npx vercel env add` or Dashboard; `NEXT_PUBLIC_API_URL` missing on both envs. Deploy latest Phase 6/7.1.
3. **Streamlit-only requirements (optional)** — root `requirements.txt` works; if Streamlit Cloud rejects root deps, add a minimal `requirements-streamlit.txt`.
4. **Handoff** — this report.

## Blockers (no creds / approval needed to proceed)
- No `RENDER_API_KEY`, no `SUPABASE_URL`/`ANON_KEY`/`SERVICE_ROLE_KEY`, no `OPENROUTER_API_KEY`, no `PG_PASSWORD` in `.env`. Render remote deploy & Supabase remote SQL application cannot be performed here.
- No approval to commit/push/deploy or to apply remote Supabase SQL.

## Known pre-existing issues (not caused by this session)
- 2 pytest failures: `test_web_discovery.py::test_tavily_quota_exhaustion_returns_empty` and `test_tavily_used_when_configured` — Tavily network/credit failures (no `TAVILY_API_KEY` configured). Unrelated to changes.
- Background backend `:8000` and Streamlit `:8599` processes stopped (session ephemeral).
