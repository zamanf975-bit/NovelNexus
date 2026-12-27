# NovelNexus — Final Deployment Report

**Date:** 2026-12-27
**Architecture:** Next.js (TypeScript/Tailwind) on Vercel (frontend) + FastAPI (Python) on Render (backend) + Supabase PostgreSQL (database). Streamlit (`frontend/`) is legacy and is not part of the active production deployment.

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
- `requirements-backend.txt`: Removed `crewai`, `chromadb`, `fastembed` (lazy-imported, disabled by default)
- `runtime.txt`: Created with `python-3.11` for Render
- `backend/api/books.py`: Added `offset` and `sort` parameters to `GET /books/`
- `frontend-next/src/lib/supabase.ts`: Normalize Supabase URL (strip `/rest/v1/` suffix)
- `frontend-next/src/lib/recommendations.ts`: Improved error reporting, graceful `fetchExcludedBookIds`

### Database Migration
- Supabase PostgreSQL schema already at Alembic head (`0005_book_details`) — all 13 tables present
- 125 books imported (49 original + 76 new from `catalog_seed_expansion_importable.json`)
- 122 book_details, 44 genres, 286 themes, 154 tags, 258 book_genres, 500 book_themes, 429 book_tags
- 13 original users preserved (plus 1 test user `prodtest@example.com` created later during testing, id 14) and 1 library entry preserved (no data loss)

### Files Modified
- `backend/core/config.py`, `backend/services/query_preferences.py`, `backend/services/recommendation_scoring.py`, `backend/services/semantic_recommendation_service.py`, `backend/api/books.py`, `backend/services/book_service.py`, `requirements-backend.txt`, `runtime.txt`, `frontend-next/src/lib/supabase.ts`, `frontend-next/src/lib/recommendations.ts`, `frontend-next/src/app/page.tsx`, `frontend-next/src/lib/api.ts`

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

### Render (FastAPI backend): LIVE and verified
- Production URL: `https://novelnexus-api.onrender.com`
- Health: `GET /health` → 200 `{"status": "healthy", "application": "NovelNexus"}`
- Database health: `GET /health/database` → 200 `{"database": "connected", "status": "healthy"}`
- Authentication: Register (201), Login (200, JWT issued), `/auth/me` (200)
- Catalog: `GET /books/?limit=5` → 200 (5 books from 125); `GET /books/?sort=asc&limit=3` → 200 (Sky Pride, Cradle, ACOTAR)
- Recommendations: `POST /recommendations/search` → 200, mode=deterministic_fallback, 5 results
- Library CRUD: Add (201), List (200), Delete (204) — all verified on live backend
- Backend connects to Supabase PostgreSQL via pooler (`DB_BACKEND=postgresql`)
- `render.yaml` configures build (`pip install -r requirements-backend.txt`) and start (`uvicorn backend.main:app --host 0.0.0.0 --port $PORT`)

### Vercel (Next.js frontend): LIVE and verified
- Production: `https://novelnexus-alpha.vercel.app` (aliases `https://novelnexus-3p5dli5r8-lynx-2793.vercel.app`)
- Deployment ID: `dpl_7gST3RMQtGVaAe7H1FAYYuS2XDQN`, status **Ready**, build success
- Live HTTP checks: `GET /` → **200** (15,603 bytes), `GET /discover` → **200**
- Vercel project root directory: `frontend-next` (set via CLI; reproducible from GitHub `main`)
- Next.js source committed to GitHub (`frontend-next/`), build artifacts and secrets gitignored
- Typecheck: `tsc --noEmit` passes; tests: 29/29 passed
- Note: Vercel Deployment Protection (`vercel_authentication`) is enabled; preview/anon access may redirect to Vercel login. Git integration is not installed (auto-deploy on push unavailable; install the Vercel GitHub app at https://github.com/apps/vercel to enable auto-deploy). Redeploy manually via CLI if needed.

### Streamlit (legacy)
- `frontend/app.py` (Streamlit) is preserved as legacy code but is **not** part of the active production deployment.
- No Streamlit Cloud deployment is configured or required. The Next.js frontend on Vercel is the active frontend.

---

## 4. Actual Production URLs

| Service | URL | Status |
|---|---|---|
| Vercel Next.js frontend (production) | `https://novelnexus-alpha.vercel.app` | ✅ Live (HTTP 200 on `/` and `/discover`) |
| Render FastAPI backend | `https://novelnexus-api.onrender.com` | ✅ Live (`/health` 200, `/health/database` 200) |
| Supabase PostgreSQL | `aws-0-ap-southeast-1.pooler.supabase.com:5432` | ✅ Connected (verified) |
| Streamlit (legacy) | N/A | Legacy — not deployed, not part of active production |

### Supabase database state (verified 2026-12-27)
- Alembic head: `0005_book_details`
- `books`: 124 (was 125; duplicate Sky Pride ID 7 deleted), `book_details`: 122, `genres`: 44, `themes`: 286, `tags`: 154
- `users`: 15 (13 original + 1 test user `prodtest@example.com` + 1 test user `testsearchverify`)
- `user_library_entries`: 1 (preserved)
- `user_auth_mapping`: does not exist (legacy Auth SQL not applied — app uses FastAPI JWT, not Supabase Auth)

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
- `3324c8f` - Update report with production search repair and verification results

### Search unification (2026-12-27)
- **Discover page**: Replaced the separate Supabase direct-search ("Recommendation demo") with the backend search API (`/recommendations/search`). Both the natural-language search and the catalog/filter section now use the same backend pipeline.
- **Removed**: `fetchCatalogRecommendations`, `fetchExcludedBookIds`, `friendlySupabaseError`, `getSupabaseBrowserClient`, `isSupabaseConfigured` imports from Discover page. Supabase client no longer used for search.
- **Google OAuth**: Documented required env vars in `render.yaml` (GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI, GOOGLE_FRONTEND_REDIRECT_URI). Backend endpoint `/auth/google/authorize` returns 503 until credentials are set (correct behavior). User must create OAuth 2.0 credentials in Google Cloud Console and set them in Render dashboard.
- **Verified**: Vercel production redeployed (`dpl_44EmaYAhVYuCraN5MtGN2Zrc2o9T`), `GET /` -> 200. Backend search `POST /recommendations/search` -> 200, 5 results. Google OAuth endpoint returns 503 (not configured, as expected without credentials).
- **Typecheck**: passes. **Tests**: 29/29 frontend, 4/4 backend (book tests).

---

## 6. Remaining Blockers and Limitations

### Blockers requiring user action
| Blocker | What's needed | One action required |
|---|---|---|
| DB credential rotation | The Supabase DB password was exposed in an earlier report (now redacted) | Rotate the Supabase database password in the Supabase Dashboard (Settings → Database → Reset password) and update `.env`/Render secret accordingly |
| Vercel git integration | Auto-deploy on push is unavailable | Install the Vercel GitHub app at https://github.com/apps/vercel to enable auto-deploy (manual CLI deploy works) |
| `prodtest@example.com` test user (id 14) | Extra user created during prior testing | Leave as-is or delete if desired (user deletion is out of scope for automated changes) |

### Known recommendation quality limitations (honestly recorded)
- The deterministic fallback ranker (production mode on Render Free, no FastEmbed) uses keyword/metadata matching, not semantic embeddings.
- Cultivation/xianxia false positives: books with cultivation elements (e.g., "Defiance of the Fall", "Sky Pride") may still appear for queries that should exclude them, because structured metadata (tags/themes) does not always explicitly tag "cultivation" as a genre. The `content_to_avoid` filter checks tag/genre/theme names, but if a book's metadata lacks an explicit cultivation tag, it may not be filtered.
- Explanations are grounded in actual metadata but may include generic fallback text when metadata is sparse.
- The `MIN_SEMANTIC_SIMILARITY` floor (0.65) and cosine-to-score mapping are provisional and not calibrated against a labeled dataset.
- The catalog (124 books) is small; recommendation diversity is limited by catalog size and metadata coverage.
- `user_auth_mapping` table does not exist in Supabase; library exclusion in the frontend Supabase demo is skipped gracefully (returns empty exclusion set). The FastAPI backend handles library via JWT auth independently.

### Obsolete instructions removed
- Streamlit is legacy; no Streamlit Cloud deployment is needed or configured.
- Render service is already deployed and live; no manual creation needed.
- Legacy Supabase Auth SQL (`user_auth_mapping.sql`, `rls_policies.sql`, `rpc_functions.sql`) is not required by the current FastAPI JWT architecture and should not be applied.

---

## 7. What the User Must Do Next

1. **Rotate the Supabase database password** (security — required):
   - Supabase Dashboard → Settings → Database → Reset password
   - Update local `.env` (`PG_PASSWORD`) and the Render secret (`PG_PASSWORD`) with the new value
   - Do not paste the password into any report or chat

2. **Install Vercel GitHub app** (optional, for auto-deploy):
   - Visit https://github.com/apps/vercel and install on `zamanf975-bit/NovelNexus`
   - This enables automatic Vercel redeployment on push to `main`
   - Until then, redeploy manually via `npx vercel deploy --prod` from `frontend-next/`

3. **Verify production**:
   - Open https://novelnexus-alpha.vercel.app → register/login → search recommendations → check library
   - Backend API: https://novelnexus-api.onrender.com/health and /health/database

No other manual setup is required. Render and Vercel are already deployed and live. Streamlit is legacy and not part of the active deployment.

---

## 8. Git Status and Safe Files

- **Current commit**: `144055f` -- "Unify Discover search to use backend API; document Google OAuth env vars" (pushed to `origin/main`)
- Working tree: clean
- Credentials in this commit and reports: **redacted** (DB password and Tavily key replaced with placeholders; no secret values committed)
- `.env`, `.kilo/`, `data/`, `*.log`, `frontend/.streamlit/secrets.toml` remain uncommitted/ignored — never commit these
- `frontend-next/` is now tracked (its own `.gitignore` handles build artifacts and secrets)

**Key implementation files (committed):** `backend/services/semantic_recommendation_service.py` (hybrid `lexical_weight`, `reindex_embeddings`/manifest, passage cache), `backend/services/recommendation_scoring.py` (ability-acquisition tags, progression/gender matching), `backend/services/query_preferences.py` (expanded `_THEME_PHRASES`, exclusion subtraction), `backend/api/books.py` (`offset` + `sort` params), `backend/services/book_service.py` (sort support), `render.yaml`, `supabase/config.toml`, `supabase/functions/*` (Edge sources), `frontend-next/src/lib/supabase.ts` (URL normalization), `frontend-next/src/lib/recommendations.ts` (error reporting, graceful exclusion), `frontend-next/src/app/page.tsx` (homepage sort=asc).

Do NOT commit: `.env`, `.kilo/`, `data/`, `*.log`, `frontend/.streamlit/secrets.toml`, `frontend-next/.env.local`, `frontend-next/.next/`, `frontend-next/node_modules/`.