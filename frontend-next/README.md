# NovelNexus frontend (Next.js)

Production-oriented Next.js + TypeScript frontend for NovelNexus, intended for
Vercel. It talks to the existing FastAPI backend (intended for Render) and the
existing MySQL database. **The Streamlit frontend (`../frontend/`) is preserved
unchanged as a working fallback**; nothing in this directory modifies it.

## Run locally

Prerequisite: Node.js >= 20.9.

```powershell
cd frontend-next
Copy-Item .env.local.example .env.local   # adjust NEXT_PUBLIC_API_URL if needed
npm install
npm run dev        # http://localhost:3000
```

Run the FastAPI backend separately (from the repository root, Streamlit setup):

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Checks:

```powershell
npm run typecheck
npm test
npm run build
```

## Configuration

| Variable | Where | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Vercel project env / `.env.local` | Base URL of the FastAPI backend, e.g. `https://novelnexus-api.onrender.com`. No host is hard-coded in source; unset ⇒ API calls fail with a clear "not configured" message. |
| `CORS_ALLOW_ORIGINS` | Render backend env | Comma-separated browser origins allowed to call the API (see compatibility note below). Default: `http://localhost:3000,http://127.0.0.1:3000`. |

No API secrets live in this app: the browser only holds the user's own JWT
(from login/Google exchange) in `localStorage` and sends it as
`Authorization: Bearer …`, exactly the existing backend contract.

## Google Sign-In configuration (backend side, unchanged contract)

The button links to `{NEXT_PUBLIC_API_URL}/auth/google/authorize`. The backend
then validates `state` (cookie + single-use server state), exchanges the code,
and redirects to its configured `GOOGLE_FRONTEND_REDIRECT_URI` with a one-time
`sess` code, which `/auth/callback` exchanges via `POST /auth/google/session`.
For the Next.js origin to work, the **backend** settings must define:

- `GOOGLE_REDIRECT_URI` = `{backend origin}/auth/google/callback`
  (and that exact URL registered in the Google OAuth client), and
- `GOOGLE_FRONTEND_REDIRECT_URI` = the Next.js origin (e.g.
  `https://your-app.vercel.app`, locally `http://localhost:3000`).

These are server-side `.env` values on the backend host; this phase does not
modify any `.env` file.

## Backend compatibility issue (documented before the backend change)

**Issue:** `backend/main.py` installs no CORS middleware. The Streamlit app
never needed one because its server calls the API directly
(server-to-server). A browser app on a different origin (localhost:3000, or a
Vercel domain calling a Render domain) sends cross-origin requests with an
`Authorization` header, which browsers block without CORS headers — every
authenticated Next.js call would fail in the browser even though the same
calls succeed from Streamlit/curl.

**Minimal fix applied in N1 (no API contract change):** `CORSMiddleware` with
an explicit, environment-configured origin allowlist
(`CORS_ALLOW_ORIGINS`, defaulting to the two local dev origins),
`allow_credentials=False` (auth is Bearer-header based, not cookie based, so
no wildcard/credential combination is introduced), methods
GET/POST/PUT/PATCH/DELETE/OPTIONS, headers Authorization/Content-Type.
Routes, schemas, status codes, and the Google OAuth state flow are untouched.
Covered by `tests/test_cors_preflight.py`.

## Routes

`/` home + featured · `/discover` natural-language search, personalized picks,
catalog, add/import · `/books/[id]` details + metadata edit · `/library` ·
`/profile` · `/login`, `/register`, `/auth/callback` (Google return).
