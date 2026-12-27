# Phase N1 — Next.js + TypeScript Frontend Migration — Completion Report

Date: 2026-12-11
Status: **Implemented and verified locally (typecheck, unit tests, production
build, live read-only integration checks, backend test subset). Not claimed
production-ready until the operator acceptance checks in "Known blockers" are
run with a real account on the target Vercel/Render deployment.**

The Streamlit frontend is preserved untouched as the working fallback
(`git status -- frontend` shows no changes). No `.env` modified, no MySQL
data/schema/migrations touched, no Supabase migration, no Git commit/push,
no new AI provider, recommendation logic remains entirely in Python.

## Exact commands to run locally

Prerequisite: Node.js >= 20.9 (this machine had none installed; verification
used a portable Node v26.15.0 under the temp folder — operators should use a
normal Node LTS install).

Backend (existing, from repo root):

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

New frontend:

```powershell
cd frontend-next
Copy-Item .env.local.example .env.local   # NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
npm install
npm run dev                               # http://localhost:3000
```

Checks: `npm run typecheck` · `npm test` · `npm run build`

Production (intended): deploy `frontend-next/` to Vercel with
`NEXT_PUBLIC_API_URL=https://<render-backend>`; on Render set
`CORS_ALLOW_ORIGINS=https://<vercel-app>` (plus any preview/local origins).

## Backend compatibility issue (documented before changing backend code)

`backend/main.py` had **no CORS middleware** — the Streamlit app never needed
one (server-to-server). A cross-origin browser app sending
`Authorization: Bearer …` headers would be blocked by every browser. Minimal,
documented fix applied (see `frontend-next/README.md`, written before the
backend edit): `CORSMiddleware` with an explicit env-configured allowlist
(`settings.cors_allow_origins`, default
`http://localhost:3000,http://127.0.0.1:3000`), `allow_credentials=False`
(bearer-header auth, no cookie auth introduced), methods
GET/POST/PUT/PATCH/DELETE/OPTIONS, headers Authorization/Content-Type.
No route, schema, status-code, or OAuth-state behaviour changed.

## Files created

- `frontend-next/package.json` / `package-lock.json` — next 16.5.1, react/react-dom
  19.3.1; dev: typescript, tailwindcss 4.3.5 + @tailwindcss/postcss, vitest, @types/*
  (no other runtime deps; no icon/font/chart libraries)
- `frontend-next/tsconfig.json` (Next build auto-added `react-jsx` + `.next/dev/types`),
  `next.config.ts`, `postcss.config.mjs`, `vitest.config.ts`, `.gitignore`,
  `.env.local.example`, `README.md`, `public/icon.svg`
- `frontend-next/src/app/` — `layout.tsx`, `globals.css` (Tailwind v4 dark theme),
  `page.tsx` (home), `discover/page.tsx`, `books/[id]/page.tsx`,
  `library/page.tsx`, `profile/page.tsx`, `login/page.tsx`, `register/page.tsx`,
  `auth/callback/page.tsx`
- `frontend-next/src/components/` — `header.tsx` (responsive nav/logout),
  `book-card.tsx`, `book-cover.tsx`, `recommendation-card.tsx`, `states.tsx`
  (loading/empty/error), `google-button.tsx`
- `frontend-next/src/lib/` — `config.ts` (env-only API base URL),
  `types.ts` (mirrors FastAPI schemas), `errors.ts` (`ApiError` + friendly
  messages mirroring Streamlit `friendly_error()`), `api.ts` (centralized typed
  client: 15s default timeout, 120s search timeout, bearer injection, FastAPI
  `detail`/422 unwrapping), `auth.tsx` (session context + localStorage token,
  `/auth/me` validation, Google one-time-code exchange with in-flight dedupe),
  `cover.ts` (Streamlit-parity cover URL normalization)
- `frontend-next/tests/` — `api.test.ts`, `errors.test.ts`, `cover.test.ts`,
  `auth-storage.test.ts` (25 tests)
- `tests/test_cors_preflight.py` (3 tests)
- This report.

## Files modified (backend, strictly necessary CORS only)

- `backend/main.py` — CORS middleware block (+10 lines, commented)
- `backend/core/config.py` — `cors_allow_origins` setting (env-configurable)
- Nothing under `frontend/` (Streamlit); no `.env`; no schemas/routes/services.

## Features migrated

Auth (register→auto-login mirroring Streamlit, login, logout, session restore
via stored token + `GET /auth/me` validation with invalid-token discard,
Google Authorization Code flow entry + `/auth/callback` one-time `sess`
exchange + `gauth_error` handling, URL scrubbed after capture); home hero +
NL-search deep link + genre tiles + featured books; Discover NL search
(`POST /recommendations/search`, mode/message/research_status shown honestly,
default limit 10 selectable 4–12); personalized recommendations
(`GET /recommendations/?limit=4`); catalog browse with server-side `q`/`genre`
(`GET /books/`); recommendation cards with explanation, score (labelled "not
a probability"), matching chips, analyst rank, evidence-confidence, source
links, and the full suitability/evidence expander (description/metadata
assessments, ratings, review sentiment/findings, missing data); book details
page (metadata grid, genres/themes/tags, caller status, library add) +
metadata edit (`PATCH /books/{id}`); manual book creation and Royal Road
import (Streamlit Discover parity); My Library (list, status/rating/chapters/
notes update, remove); Profile & preferences (get with 404-before-first-save
treated as empty exactly like Streamlit, update incl. reading preferences);
guest browsing of home/catalog/book-details (optional-auth endpoints);
loading/empty/error states throughout; responsive mobile menu + grids.

## Features not yet migrated

- **Google Books cover fallback lookup** (Streamlit `get_google_books_cover`):
  books without `cover_url` get the typographic cover instead of a Google
  Books image. Stored covers display normally.
- **Streamlit-only separate "Recommendations" page**: its functionality is
  migrated into Discover (same endpoint); there is no separate Next route.
- `frontend/pages/*.py` and most `frontend/components/*.py` are 0-byte
  placeholders not imported by `app.py`; nothing to migrate there.
- GIS `id_token` Google path (`POST /auth/google`): exists in
  `api_client.google_login` but is unused by Streamlit; the authorize-flow
  (the flow Streamlit actually uses) is the one migrated.

## API endpoints consumed

`GET /health` · `POST /auth/register` · `POST /auth/login` ·
`GET /auth/google/authorize` (full-page navigation) ·
`POST /auth/google/session` · `GET /auth/me` · `GET /books/` ·
`GET /books/{id}` · `POST /books/` · `PATCH /books/{id}` ·
`POST /books/import/royalroad` · `GET /recommendations/` ·
`POST /recommendations/search` · `GET /library/` · `GET /library/{id}`
(client method; UI uses list/update/delete) · `POST /library/{id}` ·
`PATCH /library/{id}` · `DELETE /library/{id}` · `GET /profile/` ·
`PUT /profile/`. All requests go through `src/lib/api.ts`; no host is
hard-coded (base from `NEXT_PUBLIC_API_URL` only).

## Tests and build results

- `npm run typecheck` — **PASS** (exit 0)
- `npm test` (Vitest) — **PASS, 25/25** (API URL/auth-header/body construction,
  401/422/network/timeout/not-configured error handling, 204 delete, friendly
  error mapping parity with Streamlit, cover normalization, token storage,
  `safeNextPath` open-redirect guard)
- `npm run build` — **PASS** (Next 16.5.1 Turbopack; routes `/`, `/discover`,
  `/books/[id]` (dynamic), `/library`, `/profile`, `/login`, `/register`,
  `/auth/callback`)
- Live integration (production server + real backend/MySQL, then stopped):
  home/discover/login/book pages HTTP 200 with expected SSR content (login/
  register/discover-search render client-side behind `useSearchParams`
  Suspense; strings verified in built bundles); `GET /books/?limit=1` returned
  real catalog JSON; CORS preflight from `http://localhost:3000` → 200 with
  correct `access-control-allow-origin`/headers; wrong-password login → 401
  `Invalid email or password`; bogus-token `GET /auth/me` → 401.
- Backend pytest subset (auth, Google OAuth/auth, books, library, profile,
  public browsing, recommendations, api_client, frontend auth store, new
  CORS): **100 passed** (basetemp under temp; pre-existing pytest-cache
  permission warning only). `git diff --check` on backend edits: exit 0.

## Known blockers / operator acceptance still required

1. **Authenticated live E2E was not executed against the real DB** (registering
   or writing library data would violate this phase's no-MySQL-writes rule,
   and no credentials may be fabricated). Login-success, Google round-trip,
   library writes, and NL search with a real account must be smoke-tested by
   the operator; logic is covered by unit tests with mocked fetch + the
   backend pytest suite against test DBs.
2. **Google OAuth production config**: backend env must set
   `GOOGLE_REDIRECT_URI=<backend>/auth/google/callback` (registered in the
   Google console) and `GOOGLE_FRONTEND_REDIRECT_URI=<Next origin>`; defaults
   still point at Streamlit (`:8501`). No `.env` was modified in this phase.
3. **Deployment env**: Vercel `NEXT_PUBLIC_API_URL` and Render
   `CORS_ALLOW_ORIGINS` must list the real origins; the CORS default only
   covers local dev.
4. **Token storage tradeoff**: the JWT lives in `localStorage` (required for
   browser-direct bearer calls; Streamlit hides it server-side). It is never
   put in URLs/logs/markup and React-escaped rendering is used throughout,
   but any future XSS would expose it — keep dependencies minimal/audited.
   An HttpOnly-cookie BFF would be a separate, contract-changing phase.
5. **Visual QA**: layouts are responsive by construction (mobile menu,
   `sm/lg` grids) and the production build is static-checked, but no browser
   screenshot pass was possible in this environment; do a quick
   desktop/mobile visual pass locally.
6. Node is not installed system-wide on this machine (portable temp Node was
   used for verification); `npm install` on the operator/CI machine is still
   required, and `package-lock.json` is committed-ready for reproducibility.

**Stop point:** N1 deliverable complete in `frontend-next/` with Streamlit
intact. No production-readiness claim beyond the verification above.
