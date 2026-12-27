# NovelNexus

NovelNexus is a Streamlit frontend backed by a FastAPI API and a MySQL database.
NovelNexus is a university capstone demonstrating authenticated APIs, relational
data modeling, personalized recommendations, and optional local semantic search.
This guide runs the existing application locally on Windows with PowerShell.

## Technology stack

- **Backend:** FastAPI, SQLAlchemy, PyJWT, pwdlib (argon2 hashing), python-multipart, requests
- **Frontend:** Streamlit
- **Database:** MySQL 8.x via PyMySQL; Alembic for schema migrations
- **Optional local AI:** CrewAI, FastEmbed (BAAI/bge-small-en-v1.5), ChromaDB, Ollama
- **Testing:** pytest with HTTPX TestClient

## Requirements

- Python 3.10 or newer
- MySQL 8.0 or a compatible local MySQL server
- PowerShell

## 1. Create and activate a virtual environment

From the repository root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, allow scripts for the current terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Configure MySQL and environment variables

Create a local MySQL database and application user. For example, in the MySQL
client as an administrator (choose your own password and do not commit it):

```sql
CREATE DATABASE novelnexus_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'novelnexus_app'@'localhost' IDENTIFIED BY 'choose-a-local-password';
GRANT ALL PRIVILEGES ON novelnexus_db.* TO 'novelnexus_app'@'localhost';
```

Copy the safe template and edit `.env` with your local database password and a
unique JWT signing key. Keep `.env` private and do not commit it.

```powershell
Copy-Item .env.example .env
```

You can generate a signing key locally with Python:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Paste the generated value into `JWT_SECRET_KEY` in `.env`. The required settings
are `DB_PASSWORD` and `JWT_SECRET_KEY`; the template also documents optional
application, database, JWT, and frontend API settings. `DEBUG` accepts boolean
forms such as `true`/`false`, `1`/`0`, `yes`/`no`, and `on`/`off`. It also
accepts `development`/`dev`/`debug` as true and `release`/`production`/`prod`
as false. Settings are loaded from `.env` in the repository working directory,
with process environment variables taking precedence.

## 3. Initialize an empty database with Alembic

For a brand-new, empty database only, apply the baseline and current migrations:

```powershell
alembic upgrade head
```

**Do not run this command against an existing NovelNexus database.** The current
project schema is Alembic head `0004_google_auth`. A new empty local
database should use the normal Alembic chain; do not stamp or upgrade an
existing database without comparing its schema and verifying a restorable
backup. The older `scripts/create_tables.py` helper is retained, but it does
not perform schema upgrades.

## 4. Start FastAPI

Open a PowerShell terminal at the repository root, activate the virtual
environment, then run:

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

The API root is <http://127.0.0.1:8000>, interactive API documentation is at
<http://127.0.0.1:8000/docs>, and the database health endpoint is
<http://127.0.0.1:8000/health/database>.

## 5. Start Streamlit

Open a second PowerShell terminal at the repository root, activate the same
virtual environment, then run:

```powershell
python -m streamlit run frontend/app.py
```

The frontend connects to `http://127.0.0.1:8000` by default. Set
`NOVELNEXUS_API_URL` in `.env` if the backend uses another URL. Keep the API
running while using the frontend.

## Personal library and profile data

The catalog stores shared book metadata. Each reader's status, rating, chapter
progress, and notes are stored in a separate personal library entry. Removing a
book from a personal library does not remove the shared catalog record.
Preferred genres use normalized genre records; other structured reading
preferences are stored with the user's profile.

The API exposes `GET /library/`, `POST /library/{book_id}`,
`GET /library/{book_id}`, `PATCH /library/{book_id}`, and
`DELETE /library/{book_id}`. Library routes only read or change entries owned
by the authenticated user. Catalog `status` responses are also scoped to the
authenticated caller.

### Existing database migration safety

The migration chain is `0001_baseline` â†’ `0002_library_preferences` â†’
`0003_structured_book_metadata` â†’ `0004_google_auth`. The additive migrations
introduce personal library/preferences, structured metadata, and Google Sign-In
identity columns without deriving personal library entries from legacy
`books.status` values. The current project schema is at `0004_google_auth`. For
an existing database, inspect its actual revision and schema, verify a restorable
backup, and obtain approval before any schema operation. Never use `downgrade` to
remove these data-bearing tables.

## Personalized recommendations

The authenticated `GET /recommendations/` endpoint accepts `limit` from 1 to
50 (default 10). Discover displays the same personalized results. Recommendations
exclude every book already in the current user's library. Structured genre,
theme, tone, pacing, and length metadata is preferred; title and description
phrase matching is a fallback for each unmatched preference. A preference is
counted once even when both its structured value and description match. The
existing category weights (35%, 35%, 10%, 10%, 10%) are normalized over the
categories a user supplied. Avoided-content matches deduct up to 30 points.
Each result includes matching preferences and whether they matched structured
metadata or title/description text.

## Structured book metadata

Book responses include `genres`, `themes`, and `tags` arrays plus nullable
`tone`, `pacing`, and `length_category` fields. Create requests may include
these optional fields; omitted lists default to empty. `PATCH /books/{book_id}`
updates metadata only: omitted fields remain unchanged, while empty lists or
null scalar values clear metadata. Genres and themes accept up to 30 values;
tags accept up to 40. Term labels are limited to 80 characters and normalized
to prevent duplicate labels/links. Tone is optional text up to 60 characters,
pacing is `Slow`, `Moderate`, or `Fast`, and length is `Short`, `Medium`, `Long`,
or `Epic`.

Genres reuse the normalized catalogue already used for profile preferences.
Themes and tags use separate shared normalized catalogues and composite-key
book link tables. Existing books are not assigned guessed metadata. Royal Road
imports continue to populate reliable title, author, cover, and description
fields; structured metadata remains empty until supplied explicitly.

Migration `0003_structured_book_metadata` adds the nullable book metadata
columns and shared theme/tag catalogues and book-to-metadata link tables.
Migration `0004_google_auth` adds the nullable `users.google_sub` column (unique
index) and the non-null `users.auth_provider` column (server default `password`),
so existing password accounts remain unchanged. The current project schema
includes revisions through `0004_google_auth`. For database-specific migration
status, inspect Alembic and the live schema rather than relying on this README;
do not apply migrations to an existing database without a reviewed backup and
explicit authorization.

## Current scope

The current application includes authentication, profile preferences, a shared
book catalog with optional structured metadata, per-user libraries, explainable
deterministic recommendations, and optional local semantic/agentic search.
Agentic search uses CrewAI, Ollama, FastEmbed, and persistent local ChromaDB
when explicitly enabled. It does not download chapters. RAG over chapter
content, multi-source crawling, and review analysis are not implemented.

## Architecture

```mermaid
flowchart TD
    Browser[Browser / Streamlit UI] -->|HTTP| Streamlit[Streamlit Frontend]
    Streamlit -->|API calls| FastAPI[FastAPI Backend]
    FastAPI -->|JWT authentication| Auth[(Auth: email/password + Google OAuth)]
    FastAPI --> MySQL[(MySQL: users, books, library, profile)]
    FastAPI -.->|optional| Chroma[(ChromaDB: book vectors)]
    FastAPI -.->|optional| Ollama[Ollama LLM]
    FastAPI -.->|optional| CrewAI[CrewAI recommendation agents]
```

## Google OAuth Setup

NovelNexus supports Google Sign-In using the OAuth 2.0 Authorization Code Flow. The OAuth client secret stays on the backend only and is never exposed to Streamlit.

1. In the [Google Cloud Console](https://console.cloud.google.com/), create an OAuth 2.0 Client ID of type **Web application**.
2. Add the authorized redirect URI:
   `http://127.0.0.1:8000/auth/google/callback`
   (matches `GOOGLE_REDIRECT_URI`; production must use HTTPS).
3. Copy the Client ID and Client Secret into your local `.env`:
   ```dotenv
   GOOGLE_CLIENT_ID=your-google-client-id
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback
   ```
4. After sign-in, the browser returns to the Streamlit frontend URL
   (`GOOGLE_FRONTEND_REDIRECT_URI`, default `http://localhost:8501`).
5. Leave these values blank to disable Google login; email/password authentication still works.

Google accounts are not automatically linked to existing password accounts that share the same email address.

## Known local-demo limitations

- A local MySQL 8+ instance is required; the application does not ship a bundled database.
- OAuth state and session stores are in-memory per backend process; restarting FastAPI or Streamlit clears them (sign in again).
- Agentic recommendations and semantic search are opt-in and require Ollama plus `requirements-ai.txt`.
- The demo catalog is small; recommendation scores illustrate the ranking pipeline rather than prove recommendation quality.
- Web discovery (Royal Road / Tavily / Exa) is disabled by default and is free-tier only.

## University demonstration walkthrough

1. Start FastAPI and Streamlit using the commands above, then open the local
   Streamlit URL.
2. Register or sign in, set profile preferences, and browse the shared catalog.
3. Add a catalog book to the personal library and update its reading status,
   rating, progress, or notes. These values belong to the signed-in user.
4. Open Discover to see deterministic recommendations with their matching
   evidence. The demo catalog currently contains only a small number of books,
   so recommendation scores illustrate the ranking pipeline rather than prove
   recommendation quality.
5. Optionally enable semantic search as described below. Its model is downloaded
   on the first search if it is not already in the local cache; the base app and
   normal test suite do not load that model.

## Run the regression tests

Install the dependencies above, then run from the repository root:

```powershell
python -m pytest -q
```

The API tests use a fresh SQLite database file in pytest's temporary directory
for each test and override the database dependency. They do not connect to the
configured MySQL database and do not require the MySQL service to be running.
The temporary test tables are dropped and the engine is disposed after each
test.

## Application logs

FastAPI and Streamlit write application logs to the console and to the rotating
file `logs/novelnexus.log` in the repository. The log directory and rotated
files are ignored by Git. The current file rotates at 5 MiB and keeps five
backups. To inspect recent entries in PowerShell:

```powershell
Get-Content .\logs\novelnexus.log -Tail 100
```

For an alternate local log directory (including temporary test runs), set
`NOVELNEXUS_LOG_DIR` before starting the application.

Request logs include the HTTP method, route template, response status, and
duration. API errors include a sanitized endpoint and status. Passwords,
authorization values, tokens, email addresses, request bodies, and query
strings are excluded or redacted; unexpected backend errors include a
sanitized traceback in the log file.

## Optional semantic novel search

The Discover page includes a one-shot natural-language catalog search. The
optional FastEmbed provider uses `BAAI/bge-small-en-v1.5` on CPU and combines
fixed-scale cosine relevance with the existing deterministic profile score.
It searches only book titles, authors, descriptions, and available structured
metadata; it does not read chapter content or save queries or embeddings to
MySQL. Cosine similarities below `0.65` are omitted. Similarities from `0.65`
to `1.0` map linearly to semantic relevance from `0` to `100`; the hybrid score
is `70% semantic relevance + 30% deterministic positive profile score - the
existing avoid-content penalty`, clamped to `0â€“100`. The threshold is a
provisional MVP setting, not a quality claim. Scores are ranking values, not
probabilities, and do not depend on the number of candidate books.

The feature is disabled by default. To install its optional dependency and
enable it in the local `.env` file:

```powershell
python -m pip install -r requirements-ai.txt
```

Set these local environment values:

```dotenv
SEMANTIC_RECOMMENDATIONS_ENABLED=true
SEMANTIC_MODEL_CACHE_DIR=models/fastembed
```

Restart FastAPI after changing the settings. The model is loaded only after the
first semantic search, then reused for that backend process. If it is not
cached, FastEmbed downloads the model on that first search; no model download
occurs at application startup or during the regular pytest suite. The cache
directory can be changed with `SEMANTIC_MODEL_CACHE_DIR` and is excluded from
Git. If semantic search is disabled or inference fails, the endpoint returns
the existing deterministic profile recommendations and labels them as a
fallback. For isolated feature tests, run `python -m pytest -q`; tests use
fake embedding providers and do not load or download the model.

## Optional CrewAI and Chroma local discovery

Install the optional local AI dependencies in the active virtual environment:

```powershell
python -m pip install -r requirements-ai.txt
ollama pull llama3.2:latest
```

Set the following values in the local `.env` file to enable the workflow:

```dotenv
AGENTIC_DISCOVERY_ENABLED=true
AI_OLLAMA_BASE_URL=http://127.0.0.1:11434
AI_OLLAMA_MODEL=llama3.2:latest
CHROMA_PERSIST_DIRECTORY=chroma_data
CHROMA_COLLECTION_NAME=novelnexus_books
AI_CANDIDATE_POOL_SIZE=20
```

Ollama must be running locally. Restart FastAPI after changing settings. On a
natural-language Discover request, four CrewAI agents run across two sequential
crews, all reusing the configured Ollama model. The Novel Preference Analyst
extracts only explicit query phrases; the Novel Discovery Researcher retrieves
candidate IDs through the Chroma catalog tool; backend hybrid scoring then ranks
those candidates and attaches source evidence; the Novel Evaluation Analyst
assesses each candidate from catalog metadata and source evidence; and the
Recommendation Analyst ranks the evaluated candidates by personal suitability and
returns short interpretations. The evaluation task feeds the recommendation task
through CrewAI task context, and both crews reuse the configured Ollama model.
CrewAI telemetry is disabled by the application for this local workflow.
FastEmbed generates catalog and query embeddings with
`BAAI/bge-small-en-v1.5` on CPU. Chroma persists vectors and catalog-only
metadata under `chroma_data/` by default; MySQL remains the source of truth.
Document hashes prevent duplicate indexing, changed metadata is upserted, and
deleted book IDs are removed on the next indexing pass. Chapters, user
preferences, and search queries are not stored in Chroma or MySQL by this
feature.

The existing `0.65` cosine threshold, hybrid score, personal-library exclusion,
and avoided-content penalty remain in effect. Extracted preferences are
accepted only when their normalized phrase appears in the submitted query.
AI interpretations are labeled as inferred; book facts and metadata evidence
continue to come from MySQL. If CrewAI, Ollama, Chroma, or model inference is
unavailable, the endpoint reports the issue and falls back to existing semantic
search or deterministic recommendations. The workflow is opt-in; ordinary
application startup and tests do not load Ollama or initialize Chroma.

## Optional Royal Road rating and review evidence (free tier only)

When agentic discovery is enabled, the Novel Evaluation Analyst can be given
genuine Royal Road rating and review evidence from the external **API.SH**
provider (a third-party dependency, not affiliated with NovelNexus or Royal
Road). This feature is **disabled by default** and is **free tier only**: the
project configuration does not permit paid usage, top-ups, subscriptions, or
fallback paid providers.

Enable it only if you accept the external dependency and have your own key. Set
these values in the local `.env` file:

```dotenv
ROYALROAD_EVIDENCE_ENABLED=true
ROYALROAD_API_KEY=your-own-api-sh-key
ROYALROAD_EVIDENCE_BASE_URL=https://api.api.sh
```

The integration runs only when the flag is `true` **and** a non-empty key is
configured; otherwise it returns empty evidence and makes no network request.
The key is sent only in the `x-api-key` header and is never logged.

Cost and safety behavior:

- According to the researched API.SH documentation, the free tier is limited to
  1,000 credits per month, and each fiction and reviews request costs one credit.
- A single uncached candidate can therefore cost up to **two credits** (one
  fiction request plus one page-1 reviews request).
- The adapter fetches only the first page of top reviews (no full pagination),
  never downloads chapter content, and never retries failed requests.
- Results (including empty results) are cached in memory for 24 hours per
  Royal Road fiction ID, so repeat searches do not spend more credits.
- Only the final limited candidate set is enriched, and only Royal Road books
  with a numeric external ID are eligible; other books receive empty evidence.
- A source failure degrades to empty evidence and never crashes the request.
- Full review text is not stored in MySQL or ChromaDB; only ephemeral evidence
  with preserved source URLs and review IDs is passed to the evaluation agent.

A local, persistent monthly credit ledger enforces a hard application-side cap
(`ROYALROAD_MONTHLY_CREDIT_LIMIT`, default 500 â€” deliberately below the
documented 1,000 free credits) at `ROYALROAD_CREDIT_LEDGER_PATH`. One credit is
reserved and persisted before each request, so concurrent requests cannot exceed
the cap, and the count survives backend restarts. Reservations are not refunded
on timeout or failure, because the provider may still have processed a timed-out
request. The ledger stores only the UTC month and a credit count â€” never API
keys, review text, or novel content. The HTTP timeout is a finite 120 seconds,
matching the provider's "at least 120 seconds" guidance, and failed requests are
never retried.

Ratings map to the genuine overall score and rating count on a 5-point scale;
reader reviews map to genuine review IDs, text, and URLs. The Evaluation Analyst
keeps actual source data separate from AI-generated sentiment and
interpretations, and recurring findings still require at least two distinct
review IDs. This feature is not exercised by the default test suite, which makes
no real API requests.

## Docker deployment

A minimal Docker Compose deployment runs three services: MySQL 8, the FastAPI
backend, and the Streamlit frontend. The backend applies Alembic migrations
(`alembic upgrade head`) to the isolated Docker MySQL on startup, so a fresh
database reaches the latest schema. The host's own MySQL and ChromaDB data are
never touched.

### Prerequisites

- Docker Desktop (Windows) or Docker Engine with the Compose plugin.
- Ports `8000` (backend) and `8501` (frontend) free on the host.

### Environment configuration

Docker reads values from a local `.env` file for variable substitution; secrets
stay on the host and are never copied into the image. Copy the template and set
at least the required values:

```powershell
Copy-Item .env.example .env
```

Set in `.env` (in addition to the existing application values):

```dotenv
# Required by the MySQL container and backend.
MYSQL_ROOT_PASSWORD=choose-a-strong-root-password
DB_PASSWORD=choose-a-strong-app-password
JWT_SECRET_KEY=paste-a-random-signing-key
```

`DB_NAME`, `DB_USER`, `DB_PORT`, `JWT_ALGORITHM`, and the optional feature flags
already have sensible defaults in `docker-compose.yml`.

### Build and start

```powershell
docker compose up --build -d
```

### Application URLs

- Streamlit frontend: http://localhost:8501
- FastAPI backend: http://localhost:8000 (interactive docs at `/docs`)
- Health: http://localhost:8000/health and `/health/database`

### Shutdown

```powershell
docker compose down
```

The MySQL data is stored in the named volume `mysql_data` and survives
`docker compose down`. To also delete the database volume (destructive), run
`docker compose down -v`.

### Optional: connect containers to host Ollama

The AI workflow is disabled by default. To use Ollama already running on the
host, pull the model on the host, then set in `.env` and restart:

```dotenv
AGENTIC_DISCOVERY_ENABLED=true
AI_OLLAMA_BASE_URL=http://host.docker.internal:11434
AI_OLLAMA_MODEL=llama3.2:latest
```

`host.docker.internal` resolves to the host from Docker Desktop. The image does
not bundle Ollama or any model; AI Python dependencies (`requirements-ai.txt`)
are also not installed in the base image, so enabling agentic discovery in
Docker requires an image that installs them (for example, add
`RUN pip install -r requirements-ai.txt` to a derived image). The Royal Road
API.SH evidence remains optional and free-tier only, governed by
`ROYALROAD_EVIDENCE_ENABLED` and the existing monthly credit cap.

---

## Streamlit Community Cloud deployment (two-service architecture)

Streamlit Community Cloud runs **only the Streamlit frontend** and cannot host
the FastAPI backend or a database. NovelNexus therefore needs two deployments:

1. **FastAPI backend** on a host that supports background services (Render free
   web service, Fly.io, Railway, or similar).
2. **Streamlit frontend** on Streamlit Community Cloud, pointed at the backend
   URL.

The Streamlit Cloud app must not be pointed at http://127.0.0.1:8000; set
NOVELNEXUS_API_URL to the public HTTPS backend URL.

### Step 1 — Deploy the FastAPI backend

Create a web service from the repository root with:

- Start command: python -m uvicorn backend.main:app --host 0.0.0.0 --port \
- Build/install: pip install -r requirements.txt
- Environment variables: the values in .env.example, including
  NOVELNEXUS_API_URL is **not** needed by the backend. Set PG_* for
  Supabase PostgreSQL or DB_* for a managed MySQL. Set JWT_SECRET_KEY to a
  long random value. Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET,
  GOOGLE_REDIRECT_URI (must be the HTTPS backend callback) and
  GOOGLE_FRONTEND_REDIRECT_URI (the Streamlit Cloud URL) for Google OAuth.
- Keep AGENTIC_DISCOVERY_ENABLED=false unless the host installs

equirements-ai.txt and has an Ollama-compatible model (Ollama is not
  available on Streamlit Cloud). Use OpenRouter (OPENROUTER_API_KEY,
  OPENROUTER_MODEL) for cloud LLM features if needed.

Apply migrations once: lembic upgrade head (or rely on the backend startup
hook if configured).

### Step 2 — Deploy the Streamlit frontend on Community Cloud

1. Push the repository to GitHub (see the Git status below; do not commit
   secrets).
2. In Streamlit Community Cloud, create an app and choose the repository,
   branch, and main file rontend/app.py.
3. Under **Advanced settings ? Python**, choose Python 3.11 or 3.12 (the app
   is tested on 3.13 but 3.11/3.12 are safer for dependency wheels).
4. Install requirements: Streamlit Cloud reads
equirements.txt from the
   repository root. The root file includes backend and AI dependencies; if
   that is too heavy, use a Streamlit-only requirements file that includes
   streamlit,
equests, pydantic, pydantic-settings, python-dotenv,
   pwdlib[argon2], PyJWT, python-multipart (for the frontend's backend
   contract) — the frontend does not need SQLAlchemy or FastAPI at runtime
   because it talks HTTP to the backend. Verify before relying on this.
5. Add secrets in **App settings ? Secrets**:
   `	oml
   NOVELNEXUS_API_URL = "https://YOUR-BACKEND-EXAMPLE.fly.dev"
   `
   Optionally set GOOGLE_CLIENT_ID only if a client-side Google flow is
   added; the current app delegates Google OAuth to the backend.
6. Deploy. The app will show the sidebar navigation (Home, Discover,
   Recommendations, My Library, Profile) once the backend is reachable.

### Streamlit Cloud limitations to document

- No background processes: the FastAPI backend must be a separate host.
- No local MySQL or Ollama: use Supabase/PostgreSQL for the backend and
  OpenRouter (or another remote LLM) for cloud AI. Ollama remains local-only.
- Secrets are never exposed to the browser; rontend/services/auth_store.py
  keeps the JWT server-side and carries only an opaque session id in the URL.
- Streamlit reruns the script on every interaction; the app's in-memory session
  store and rate-limit stores reset on backend restarts (sign in again).

### Recommended deployment order

1. Deploy the backend and verify `/health` and `/health/database`.
2. Confirm the Supabase catalog, then run database migrations.
3. Deploy the Streamlit frontend and set `NOVELNEXUS_API_URL`.
4. Register a test account, browse Discover, add a library entry, and test Recommendations.
