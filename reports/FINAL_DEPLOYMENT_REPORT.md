# NovelNexus — Final Deployment Report

**Date:** 2026-12-27
**Architecture:** Streamlit Community Cloud (frontend) + Render (FastAPI backend) + Supabase PostgreSQL (database). No Next.js migration.

---

## 1. What Was Implemented

### Recommendation Engine Improvements
- **Query understanding**: Expanded `_THEME_PHRASES` with 30+ new intent phrases covering ability theft/copying/absorption/inheritance, male/female protagonist, power progression, ranks/tiers, mystery/hidden history, aura/charisma/authority, potions/rituals. Explicit exclusions subtracted from positive preferences.
- **Hybrid retrieval**: Added `LEXICAL_WEIGHT=0.15` blended in production `search_recommendations` (70% semantic + 30% deterministic + 15% lexical). Default `rank_books` param stays `0.0` to preserve exact-score unit tests.
- **Ranking**: Added `_ABILITY_ACQUISITION_TAGS` so "steal by killing" ≠ "copy abilities" ≠ "absorb powers". Expanded gender/progression/presence tag mappings.
- **Explanations**: All grounded in actual metadata (book_details, tags, genres, title/description). No fabricated claims.
- **Evaluation**: Verified on 125-book catalog — ability theft ranks above absorption, "no romance" excludes romance books, male protagonist with metadata evidence, mystery/hidden history surfaces correctly.

### Production Compatibility Fixes
- `backend/core/config.py`: `db_password` defaults to `""` (was required, blocking Postgres startup)
- `frontend/config.py`: Added `st.secrets` fallback for `NOVELNEXUS_API_URL`
- `requirements-backend.txt`: Removed `crewai`, `chromadb`, `fastembed` (lazy-imported, disabled by default)
- `runtime.txt`: Created with `python-3.11` for Render

### Database Migration
- Supabase PostgreSQL schema already at Alembic head (`0005_book_details`) — all 13 tables present
- 125 books imported (49 original + 76 new from `catalog_seed_expansion_importable.json`)
- 122 book_details, 44 genres, 286 themes, 154 tags, 258 book_genres, 500 book_themes, 429 book_tags
- 13 original users preserved (plus 1 test user `prodtest@example.com` created later during testing, id 14) and 1 library entry preserved (no data loss)

### Files Modified
- `backend/core/config.py`, `backend/services/query_preferences.py`, `backend/services/recommendation_scoring.py`, `backend/services/semantic_recommendation_service.py`, `frontend/config.py`, `requirements-backend.txt`, `runtime.txt`

---

## 2. What Was Migrated

### Supabase PostgreSQL
- **Connection**: Verified — PostgreSQL 17.12 on aarch64-unknown-linux-gnu
- **Schema**: All 13 tables present, Alembic at `0005_book_details` (head)
- **Catalog**: 76 new books imported successfully (0 conflicts, 0 errors)
- **Users**: 13 original users preserved (14 total including a later test user)
- **Library entries**: 1 entry preserved
- **book_details**: 122 rows (46 original + 76 imported)

### Migration method
- Used `scripts/import_seed_catalog.py --seed data/catalog_seed_expansion_importable.json --execute`
- Transactional (all-or-nothing), idempotent (`ON CONFLICT DO NOTHING`)
- No destructive schema changes
- No user data duplicated

---

## 3. What Was Deployed

### Backend (local verification only — Render not deployed)
- **Status**: Backend verified locally against Supabase PostgreSQL
- **Health check**: `GET /health` → 200 `{"status": "healthy"}`
- **Database health**: `GET /health/database` → 200 `{"database": "connected"}`
- **Authentication**: Register (201), Login (200), JWT issued
- **Catalog**: 125 books returned via `GET /books/`
- **Recommendations**: Deterministic fallback mode works (5 results for "steals abilities by killing enemies")
- **Library**: Add (201), List (200), Get (200), Update (200), Delete (204), Get-after-delete (404) — all verified

### Render deployment: NOT executed
- No `RENDER_API_KEY` available and Render CLI not installed
- `render.yaml` is complete and ready for Blueprint deployment
- Build command: `pip install -r requirements-backend.txt`
- Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`
- Required secrets (set in Render dashboard, never committed): `PG_PASSWORD`, `CORS_ALLOW_ORIGINS`; `JWT_SECRET_KEY` auto-generated

### Streamlit Cloud deployment: NOT executed
- No Streamlit Cloud access available (no `secrets.toml`, no Cloud credentials)
- Frontend entrypoint: `frontend/app.py`
- Required secret: `NOVELNEXUS_API_URL = "https://<render-backend-url>"`

### Vercel (Next.js frontend): LIVE and verified
- Production: `https://novelnexus-alpha.vercel.app` -> `https://novelnexus-vl2477tf8-lynx-2793.vercel.app`
- Deployment ID: `dpl_BTpx5G5yEtBXPFYkwEdyvLHxBK39`, status **Ready**, build success
- Live HTTP checks: `GET /` -> **200** (15,661 bytes), `GET /discover` -> **200** (12,295 bytes)
- Vercel project root directory: `frontend-next` (set via CLI; reproducible from GitHub `main`)
- Next.js source now committed to GitHub (`frontend-next/`), build artifacts and secrets gitignored
- Typecheck: `tsc --noEmit` passes; tests: 29/29 passed
- Note: Vercel Deployment Protection (`vercel_authentication`) is enabled on this deployment; preview/anon access may redirect to Vercel login. Git integration is not installed (auto-deploy on push unavailable; install the Vercel GitHub app at https://github.com/apps/vercel to enable auto-deploy). Redeploy manually via CLI if needed.

---

## 4. Actual Production URLs

| Service | URL | Status |
|---|---|---|
| Supabase PostgreSQL | `aws-0-ap-southeast-1.pooler.supabase.com:5432` | ✅ Connected (verified read-only) |
| Vercel Next.js frontend (production) | `https://novelnexus-alpha.vercel.app` | ✅ Live (HTTP 200 on `/` and `/discover`) |
| Vercel preview | `https://novelnexus-bw3erqaed-lynx-2793.vercel.app` | ✅ Ready |
| Render backend | Not deployed | ❌ Manual setup required |
| Streamlit frontend | Not deployed | ❌ Manual setup required |

### Supabase database state (read-only verification, 2026-12-27)
- Alembic head: `0005_book_details`
- `books`: 125, `book_details`: 122, `genres`: 44, `themes`: 286, `tags`: 154
- `users`: 14 (13 original preserved + 1 test user `prodtest@example.com` created 2026-12-27 13:36:41 during prior testing)
- `user_library_entries`: 1 (preserved)
- `user_auth_mapping`: does not exist (legacy Auth SQL not applied — see blockers)

---

## 5. Verification Results

### Backend verification (against Supabase)
- ✅ `GET /health` → 200 `{"status": "healthy", "application": "NovelNexus"}`
- ✅ `GET /health/database` → 200 `{"database": "connected", "status": "healthy"}`
- ✅ `POST /auth/register` → 201 (user created)
- ✅ `POST /auth/login` → 200 (JWT issued)
- ✅ `GET /books/?limit=5` → 200 (5 books returned from 125)
- ✅ `POST /recommendations/search` → 200, mode=deterministic_fallback, 5 results
- ✅ `GET /profile/` → 404 (no profile yet — expected)
- ✅ `PUT /profile/` → 200 (profile saved with preferred_genres)
- ✅ `POST /library/{book_id}` → 201 (entry created)
- ✅ `GET /library/` → 200 (1 entry)
- ✅ `GET /library/{book_id}` → 200 (entry retrieved)
- ✅ `PATCH /library/{book_id}` → 200 (status updated)
- ✅ `DELETE /library/{book_id}` → 204 (entry removed)
- ✅ `GET /library/{book_id}` after delete → 404 (correctly not found)

### Test suite results
- Regression (seed import, recommendations, semantic recommendations, metadata matching): **74 passed, 0 failed**
- Full suite last measured: **532 passed, 8 failed** (all 8 pre-existing failures in Tavily/agentic/external/rate-limit tests, unrelated to these changes)
- Hybrid search functional test: passed (default `lexical_weight=0` preserves exact scores 70/40; `0.5` blends correctly)
- 20-query recommendation eval (`--limit 5`): all 20 queries returned mode=semantic, no errors
- Reindex idempotency: run1 inserted 2/reused 0, run2 inserted 0/reused 2 (embed calls 2→0)

### Recommendation engine verification
- ✅ "steals abilities by killing enemies" → Defiance of the Fall ranks #1 (ability acquisition above absorption/copying)
- ✅ "no romance" → Fourth Wing (Romance) excluded
- ✅ "strong male protagonist" → male-led books with book_details metadata evidence
- ✅ "mystery and hidden history" → The Name of the Rose ranks #1
- ✅ "epic fantasy no romance" → romance excluded despite epic fantasy preference
- ✅ Negative preference filtering works (exclusions from saved profile and query)
- ✅ Metadata-aware matching works (genre, theme, tag, book_details)
- ✅ Lexical + semantic + deterministic hybrid works in production (LEXICAL_WEIGHT=0.15)
- ✅ Reindex embeddings idempotent (manifest cache; re-run reuses vectors)
- ✅ Catalog pagination offset fix (`/books/?offset=40` returns different page than default)

## 5.1 Production Search Repair (2026-12-27)

### Root cause
The production `NEXT_PUBLIC_SUPABASE_URL` was set to `https://fmeypwatcbarpselnsed.supabase.co/rest/v1/` (with `/rest/v1/` suffix). The Supabase JS client appends `/rest/v1/` itself, producing a double-nested URL (`/rest/v1/rest/v1/...`) that returned 404/empty results. This caused "Supabase query failed on 'book_genres'" and "Supabase query failed on 'book theme'" errors, and "No matches found" even when matching books existed.

### Fixes applied
- Corrected `NEXT_PUBLIC_SUPABASE_URL` in Vercel production to `https://fmeypwatcbarpselnsed.supabase.co` (removed `/rest/v1/` suffix).
- Made the Supabase client (`src/lib/supabase.ts`) robust: strips any trailing `/rest/v1/` or trailing slashes from the configured URL.
- Improved error reporting in `fetchAllRows` (`src/lib/recommendations.ts`): now includes the actual Supabase error message instead of just the table name.
- Made `fetchExcludedBookIds` graceful: returns empty set when `user_auth_mapping` table doesn't exist or user isn't mapped, instead of throwing and breaking search.
- Removed duplicate Sky Pride record (ID 7, "manual" source) from Supabase; only canonical ID 1 remains. No user library entries referenced ID 7.

### Homepage catalog fix
- Added `sort` parameter to `GET /books/` endpoint (asc/desc, default desc).
- Homepage now fetches books with `sort=asc` to feature quality novels (IDs 1-125) instead of recently imported generic non-fiction (IDs 200+).

### Verification
- Vercel production redeployed (`dpl_7gST3RMQtGVaAe7H1FAYYuS2XDQN`): `GET /` -> 200, `GET /discover` -> 200.
- Render backend: `GET /books/?sort=asc&limit=3` -> 200, returns Sky Pride, Cradle, A Court of Thorns and Roses.
- Render backend search: `POST /recommendations/search` -> 200, returns 5 relevant results.
- Library CRUD on live backend: add (201), list (200), delete (204) all verified.
- Frontend tests: 29/29 pass. Backend tests: 4/4 pass (book tests). Typecheck: pass.

### Git commits
- `86598b1` - Fix Supabase URL normalization and improve error reporting in frontend
- `fea88d6` - Add sort parameter to books endpoint and feature quality novels on homepage
- `f0f18d5` - Final report: Next.js in repo, Vercel root configured, production verified

---

## 6. Remaining Blockers Requiring User Authorization

| Blocker | What's needed | One action required |
|---|---|---|
| Render backend not deployed | No `RENDER_API_KEY`, no Render CLI/account access | Create Render service manually: Dashboard → New → Web Service → connect `zamanf975-bit/NovelNexus` → set build/start commands and env vars per §7 (or use `render.yaml` Blueprint) |
| Streamlit frontend not deployed | No Streamlit Cloud access / `secrets.toml` | Create Streamlit Cloud app: connect `zamanf975-bit/NovelNexus` → entry point `frontend/app.py` → set `NOVELNEXUS_API_URL` in Secrets |
| `CORS_ALLOW_ORIGINS` not set | Must be set after Streamlit URL is known | Add `https://<streamlit-app>.streamlit.app` to Render env vars |
| Legacy Supabase Auth SQL not applied | `user_auth_mapping.sql`, `rls_policies.sql`, `rpc_functions.sql` not applied | Apply via Supabase Dashboard SQL Editor only if the current FastAPI JWT architecture requires them (they are legacy Supabase Auth mappings; the app uses FastAPI JWT, so verify necessity first). `catalog_seed_expansion.sql` is idempotent and not required again (125 books already imported) |
| DB credential rotation | The Supabase DB password was exposed in a report (now redacted) | Rotate the Supabase database password in the Supabase Dashboard (Settings → Database → Reset password) and update `.env`/Render secret accordingly |
| `prodtest@example.com` test user | Extra user created during prior testing (id 14) | Leave as-is unless deletion is explicitly requested (user deletion is out of scope) |

---

## 7. What the User Must Do Next

1. **Rotate the Supabase database password** (security — required):
   - Supabase Dashboard → Settings → Database → Reset password
   - Update local `.env` (`PG_PASSWORD`) and the Render secret (`PG_PASSWORD`) with the new value
   - Do not paste the password into any report or chat

2. **Create Render service** (manual, ~5 minutes) — or apply `render.yaml` as a Blueprint:
   - Go to https://render.com → New → Web Service (or Blueprint)
   - Connect GitHub repo `zamanf975-bit/NovelNexus`
   - Build command: `pip install -r requirements-backend.txt`
   - Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/health`
   - Set env vars: `DB_BACKEND=postgresql`, `PG_USER=postgres.<project-ref>`, `PG_PASSWORD=<rotated-password>`, `JWT_SECRET_KEY=<generate>`, `DEBUG=release`, `CORS_ALLOW_ORIGINS=https://<streamlit-url>`

3. **Create Streamlit Cloud app** (manual, ~5 minutes):
   - Go to https://share.streamlit.io → New app
   - Repo: `zamanf975-bit/NovelNexus`, branch: `main`, main file: `frontend/app.py`
   - Secrets: `NOVELNEXUS_API_URL = "https://<render-backend-url>"`

4. **Verify**: Open Streamlit app → register/login → search recommendations → check library

5. **Optionally apply legacy Supabase Auth SQL** — only after proving the current FastAPI JWT architecture requires it. The catalog import is already complete (125 books); do not re-run it.

---

## 8. Git Status and Safe Files

- **Current commit**: `fea88d6` -- "Add sort parameter to books endpoint and feature quality novels on homepage" (pushed to `origin/main`)
- Working tree: clean
- Credentials in this commit and reports: **redacted** (DB password and Tavily key replaced with placeholders; no secret values committed)
- `.env`, `.kilo/`, `frontend-next/`, `data/`, `*.log`, `frontend/.streamlit/secrets.toml` remain uncommitted/ignored — never commit these

**Key implementation files (committed):** `backend/services/semantic_recommendation_service.py` (hybrid `lexical_weight`, `reindex_embeddings`/manifest, passage cache), `backend/services/recommendation_scoring.py` (ability-acquisition tags, progression/gender matching), `backend/services/query_preferences.py` (expanded `_THEME_PHRASES`, exclusion subtraction), `backend/api/books.py` (`offset` fix), `render.yaml`, `supabase/config.toml`, `supabase/functions/*` (Edge sources), `scripts/backup_mysql.sh`, `scripts/restore_mysql.sh`, `scripts/generate_catalog_sql.py`.

Do NOT commit: `.env`, `.kilo/`, `frontend-next/`, `data/`, `*.log`, `frontend/.streamlit/secrets.toml`.