# Streamlit Community Cloud Deployment Handoff (Two-Service Architecture)

Date: 2026-12-27
Scope: Streamlit frontend readiness for Streamlit Community Cloud, with the FastAPI
backend hosted separately. **Nothing was deployed, published, or committed.**

## What was verified this session

### 1. Clean-room Cloud-build compatibility (the key result)
A fresh virtual environment containing **only root `requirements.txt`** (no
`requirements-ai.txt`, no optional AI packages) was created and used as a
Streamlit Cloud stand-in:

- Streamlit 1.69.0, Python 3.13.5: `fastembed`/`crewai`/`chromadb` all absent.
- Full `AppTest` sweep across all 7 routes (Home, Discover, Recommendations,
  My Library, Profile, Login, Register): **0 exceptions, 0 warnings**.
- A real headless server boot on 1.69.0 succeeded.
- An unreachable backend URL degraded gracefully (0 exceptions; friendly state,
  no traceback).

This proves the frontend does **not** require the optional AI dependencies at
import time, so Cloud will not fail to build because of `requirements-ai.txt`.

### 2. Streamlit version floor corrected (real defect found and fixed)
`requirements.txt` previously pinned `streamlit>=1.40`. That was wrong for the
code:

- `st.button`/`st.form_submit_button`/`st.link_button` support `width` from 1.48.
- **`st.image` only accepts `width: int` (not `"stretch"`) until 1.57**, and the
  app uses `st.image(cover_url, width="stretch")`.

Floor raised to `streamlit>=1.57,<2.0`, and the full sweep re-run on exactly
1.57.0: **0 exceptions, 0 warnings** on all 7 routes.

### 3. Deprecated API migration
All 9 `use_container_width=True` call sites in `frontend/app.py` were replaced
with `width="stretch"` (behavior-equivalent full-width, removes the deprecation
warning and future removal risk). Compile clean; 0 remaining occurrences.

### 4. Import-path bootstrap hardened (real defect found and fixed)
The bootstrap added only the repo root, but the app imports top-level modules
(`components`, `config`, `services`) that live in `frontend/`. Under Streamlit
1.57's `AppTest` this raised `ModuleNotFoundError: No module named 'components'`
on every route. The bootstrap now inserts both the app directory and the repo
root, so it works under `streamlit run`, `AppTest`, and Cloud regardless of
launcher sys.path behavior. Verified on 1.57 and 1.66.1.

## App behavior verified (local backend on MySQL)

| Check | Result |
|---|---|
| All 7 routes render (guest) | 0 exceptions, 0 warnings |
| Login with invalid credentials | Friendly "Invalid email or password", no exception |
| Register empty submit | No exception (client-side validation) |
| Register weak password (<8) | Clear pydantic error, no user created |
| `/library/`, `/profile/`, `/recommendations/`, `/recommendations/search`, `/auth/me` as guest | 401 (auth enforced) |
| `/books/` catalog | 200 (public) |
| `/auth/google/authorize` | Initiates OAuth (redirects to Google sign-in) |
| Backend boot | Uvicorn starts, `/books/` returns 200 |

Notes:
- Authenticated UI (logged-in Library/Recommendations/Profile) was **not**
  exercised end-to-end: no credentials are documented, and creating test users
  is out of bounds per the standing constraints. The FastAPI test suite covers
  authenticated behavior (532 passed).
- The local MySQL DB holds 49 books. The ~125-book expansion is a separate
  Supabase/Postgres seed (`supabase/sql/catalog_seed_expansion.sql`,
  1409 inserts) and was **not** applied. Confirm which backend/DB the Cloud
  deployment will use before going live.

## Known pre-existing failures (not caused by these changes)

- Full pytest run: 532 passed, 8 failed. Failures are in
  `test_agentic_discovery.py`, `test_agentic_external.py`,
  `test_recommendation_quality.py`, `test_recommendations.py` and involve long
  external Tavily/Royal Road evaluations (network/timing).
- `test_recommendations.py::test_recommendations_search_rate_limit_*` hangs when
  run in isolation on slow external calls; the file's diff is prior-session work
  (hard-reject scoring), unrelated to the Streamlit changes.
- These are environmental/external, not regressions from the Streamlit edits.

## Remaining deployment steps (require explicit approval)

1. Decide the backend host and DB. Streamlit Cloud cannot host FastAPI/DB or
   reach local MySQL/Ollama. Options: separate backend host (Fly.io/Railway/
   Render) with PostgreSQL, or an existing hosted backend. Render was excluded
   without approval.
2. Set the backend HTTPS URL in Streamlit Cloud secrets as `NOVELNEXUS_API_URL`
   (see `frontend/.streamlit/secrets.toml.example`). Do not use
   `http://127.0.0.1` in production.
3. If Google login is required, configure the backend Google OAuth client and
   the HTTPS redirect; the frontend only points at the backend authorize URL.
4. Apply the catalog seed to the chosen DB if the 125-book catalog is wanted
   (read-only prep file; not executed).
5. Commit/push only when explicitly requested; no public deploy without approval.

## Files touched this session

- `frontend/app.py` — 9× `width="stretch"` migration; bootstrap now adds both
  `frontend/` and repo root to `sys.path`.
- `requirements.txt` — Streamlit floor `1.40` → `1.57` (correct minimum for
  `st.image(width="stretch")`).
- `reports/STREAMLIT_CLOUD_DEPLOYMENT_HANDOFF.md` — this report.

No secrets were read, printed, or modified. No commits, pushes, or deploys were
performed.