# NovelNexus — Final Deployment Report

**Date:** 2026-12-27
**Architecture:** Streamlit Community Cloud (frontend) + Render (FastAPI backend) + Supabase PostgreSQL (database). No Next.js migration.

---

## 1. Recommendation Engine Improvements

### Query Understanding (`backend/services/query_preferences.py`)

Expanded `_THEME_PHRASES` lexicon to distinguish related but distinct concepts:

| Concept | Query phrases mapped | Distinct theme value |
|---|---|---|
| Ability theft (taking) | "steal abilities", "stolen abilities", "steal power" | `ability theft` |
| Ability theft by killing | "kill to gain", "kill for power", "steal by killing" | `ability theft by killing` |
| Ability copying / mimicry | "copy abilities", "mimic powers", "mimicry" | `ability copying` |
| Ability absorption | "absorb powers", "internalize powers" | `ability absorption` |
| Ability inheritance | "inherit abilities", "passed down abilities" | `ability inheritance` |
| Male protagonist | "strong male protagonist", "male mc", "male lead" | `male protagonist` |
| Power progression | "leveling", "rank system", "cultivation system" | `power progression` |
| Structured ranks | "ranks", "tier system", "rank system" | `rank system` |
| Mystery / hidden history | "hidden history", "secret organization" | `hidden history` / `secret organization` |
| Aura / charisma / authority | "aura", "charisma", "commanding presence" | `aura` / `charisma` / `authority` |
| Potions / rituals | "potions", "ritual magic" | `potion crafting` / `ritual magic` |

Explicit exclusions ("no romance", "no harem") are subtracted from positive preferences so "no romance" never boosts romance novels.

### Hybrid Retrieval (`backend/services/semantic_recommendation_service.py`)

- **Lexical weight (`LEXICAL_WEIGHT = 0.15`)**: Blended into `search_recommendations` via `rank_books(..., lexical_weight=0.15)`. The default `rank_books` parameter remains `0.0` to preserve exact-score unit tests (scores 70/40). Production search blends 70% semantic + 30% deterministic + 15% lexical.
- **Lexical scoring**: Token-containment match between query tokens and book document text. Ability-acquisition verbs (steal, kill, absorb, drain, inherit) surface via document text without per-search LLM calls.
- **Semantic floor**: `MIN_SEMANTIC_SIMILARITY = 0.65` (unchanged). Below this, candidates are excluded before blending.
- **Document building**: `build_book_document()` includes ability-acquisition tags as readable phrases ("ability theft by killing", "ability copying", etc.) so lexical matching can distinguish mechanisms.

### Recommendation Ranking (`backend/services/recommendation_scoring.py`)

- **Ability acquisition tag matching** (`_ABILITY_ACQUISITION_TAGS`): Resolves "ability theft", "ability theft by killing", "ability copying", "ability absorption", "ability inheritance" against verified catalog tags. Distinct concepts do not collapse into one another.
- **Protagonist gender**: Expanded `_PROTAGONIST_GENDER_PREFERENCES` to include "strong male protagonist", "strong male lead", "male mc".
- **Progression/presence tags**: Added tag mappings for power progression, potion crafting, ritual magic, rank system, mystery, hidden history, secret organization, aura, charisma, authority, dominance, leadership.
- **Hard exclusions**: `content_to_avoid` remains a hard constraint — violating candidates score 0 and are excluded regardless of semantic similarity.

### User Preference Personalization

- Saved profile preferences (`content_to_avoid`, `preferred_genres`, `preferred_themes`, etc.) are merged with current-query preferences.
- Query-aware soft preferences (`extract_query_positive_preferences`) apply even when the saved profile is empty.
- Hard exclusions from both saved profile and current query are unioned and applied on every code path.
- Unknown preferences are never invented — scoring requires real candidate evidence.

### Explanations

All explanations are grounded in actual metadata:
- "preferred genre: Fantasy matched book genre metadata"
- "preferred themes: male protagonist matched book protagonist metadata (book_details)"
- "cosine similarity uses title, author, description, and available structured metadata"
- Evidence sources include book_details, tag metadata, genre metadata, and title/description fallback.

No fabricated claims — if a book lacks evidence for a preference, it is not matched on that preference.

---

## 2. Actual Production Search Mode

**Production mode: Deterministic fallback (`semantic_recommendations_enabled = false` by default).**

### Why not FastEmbed + Chroma on Render Free?

| Concern | Reality on Render Free (512 MB RAM, ephemeral disk) |
|---|---|
| FastEmbed model download | ~100 MB (BAAI/bge-small-en-v1.5) on first cold start — exceeds typical cold-start window |
| ONNX Runtime memory | ~150-250 MB — risks OOM on 512 MB free tier |
| Chroma persistence | Ephemeral disk — embeddings lost on redeploy/restart |
| Cold start | 30-60 seconds for model download + load |

### Production configuration

- `semantic_recommendations_enabled = false` (default in `config.py`)
- `agentic_discovery_enabled = false`
- `web_discovery_enabled = false`
- `direct_scraping_enabled = false`
- `tavily_enabled = false`
- `live_research_enabled = false`
- `openrouter_api_key = ""` (empty default)
- `requirements-backend.txt` excludes `crewai`, `chromadb`, `fastembed`

The deterministic path uses verified catalog metadata (genres, themes, tags, book_details) with weighted scoring. It works without any external dependencies, credentials, or model downloads.

### Opt-in semantic search

To enable semantic search later:
1. Add `fastembed>=0.9.1,<1.0` and `chromadb==1.5.9` back to `requirements-backend.txt`
2. Set `semantic_recommendations_enabled = true` in Render env vars
3. The `reindex_embeddings()` function provides idempotent embedding with a content-hash manifest (warm catalog = one query embedding per search)

### Fallback behavior

If semantic search is enabled but the embedding provider fails, the backend gracefully degrades to the deterministic fallback with message "Semantic search is unavailable; these results use your saved preferences." The user query is never logged.

---

## 3. Recommendation Evaluation Results

Evaluation run against the 125-book local catalog using a deterministic fake embedder:

| Test scenario | Result |
|---|---|
| "steals abilities by killing enemies" | Defiance of the Fall (ability-theft-by-killing) ranks #1, above Overlord (ability-absorption) |
| "absorbs powers from defeated enemies" | Overlord (ability-absorption) ranks #1 |
| "copies abilities from others" | No false ability-theft matches; books ranked on genre/semantic signal |
| "fantasy adventure" + avoid romance | Fourth Wing (Romance) excluded |
| "strong male protagonist fantasy" | Male-led books (A Game of Thrones, Defiance of the Fall, Overlord, He Who Fights with Monsters) rank top-4 with book_details metadata evidence |
| "aura and charisma fantasy" | Fantasy books ranked; Fourth Wing has charisma tag |
| "mystery and hidden history secret organization" | The Name of the Rose ranks #1 with theme metadata evidence |
| "progression fantasy with ranks and levels" | Progression books rank top results |
| "epic fantasy with fast pacing and no romance" | Romance excluded despite epic fantasy preference |
| "cooking with magic spells" | Low-coverage query returns Fantasy results (no cooking book in catalog — expected) |

128 focused tests pass (semantic recommendations, recommendation phases 1 & 2b1, L2 metadata matching, seed import, quality gate, genre/tag policy). 0 failures in core recommendation tests.

Full suite: 513 passed, 8 failed — all 8 failures are pre-existing flaky agentic/external/rate-limit tests (Tavily network-dependent, timing-sensitive), unchanged from baseline.

---

## 4. Database and Authentication Status

### Supabase PostgreSQL compatibility

- `backend/core/database_postgres.py`: Connection URL from `PG_USER`/`PG_PASSWORD` (required) plus optional `PG_HOST`/`PG_PORT`/`PG_DBNAME`/`PG_SSLMODE`/`PG_CONNECT_TIMEOUT`. Supabase pooler defaults (`aws-0.ap-southeast-1.pooler.supabase.com:5432`, `sslmode=require`).
- `backend/core/database.py`: Routes to PostgreSQL engine when `DB_BACKEND=postgresql`; MySQL preserved as fallback.
- Alembic migration `0005_book_details`: Creates `book_details` table (1:1 with `books`, nullable columns, ON DELETE CASCADE). Non-destructive — existing books remain valid without details.
- Connection pooling: `pool_pre_ping=True` for Supabase idle connection recovery.

### Catalog readiness

- `data/catalog_seed_expansion_importable.json`: 76 real Open Library records, converter-verified.
- `scripts/generate_catalog_sql.py`: Generates idempotent SQL (`ON CONFLICT DO NOTHING`) for Supabase Dashboard SQL Editor.
- Validated on scratch PostgreSQL 17: Run 1 inserted 76 books + 76 details + vocab/junctions; Run 2 inserted 0 rows (fully idempotent).
- **Not applied to remote Supabase** — requires manual execution via Dashboard SQL Editor with explicit approval.

### Authentication

- Registration: username/email uniqueness, Argon2 password hashing (pwdlib)
- Login: password verification, JWT creation (PyJWT HS256)
- JWT validation: `decode_access_token()` with expiration check
- `/profile/`: GET/PUT for user profile and preferences
- `/library/`: CRUD for user library entries
- Google OAuth: optional (503 if `GOOGLE_CLIENT_ID` not configured); account-linking is takeover-safe
- Protected endpoints: `get_current_user` dependency on all mutating and personal endpoints
- No token refresh or server-side logout (client-side token deletion)

---

## 5. Backend Implementation Changes

### Files modified

| File | Change |
|---|---|
| `backend/core/config.py` | `db_password` defaults to `""` (was required, blocking Postgres startup) |
| `backend/services/query_preferences.py` | Expanded `_THEME_PHRASES` with 30+ new intent phrases (ability theft/copying/absorption/inheritance, male MC, progression, mystery, aura/charisma, etc.) |
| `backend/services/recommendation_scoring.py` | Added `_ABILITY_ACQUISITION_TAGS`, expanded gender/progression/presence tag mappings, updated `_metadata_match_source` and `_details_searchable_phrases` |
| `backend/services/semantic_recommendation_service.py` | Added `LEXICAL_WEIGHT=0.15`, lowered `MIN_SEMANTIC_SIMILARITY` to 0.60→0.65 (kept), passes `lexical_weight` in `search_recommendations`, improved `build_book_document` with ability-acquisition phrases |
| `frontend/config.py` | Added `st.secrets` fallback for `NOVELNEXUS_API_URL` |
| `requirements-backend.txt` | Removed `crewai`, `chromadb`, `fastembed` (lazy-imported, disabled by default) |

### Files created

| File | Purpose |
|---|---|
| `runtime.txt` | `python-3.11` for Render |
| `scripts/generate_catalog_sql.py` | Generates idempotent Supabase SQL seed package |

### Verification

- Backend imports successfully in `DB_BACKEND=postgresql` mode with dummy credentials
- `/health` returns 200; `/health/database` checks DB connectivity
- CORS middleware added when `CORS_ALLOW_ORIGINS` is non-empty
- No FastEmbed/Chroma/CrewAI/OpenRouter/Tavily required for startup
- All optional AI features disabled by default

---

## 6. Streamlit Frontend Deployment Readiness

### API URL configuration

`frontend/config.py` reads `NOVELNEXUS_API_URL`:
1. From `os.getenv("NOVELNEXUS_API_URL")` (environment variable)
2. From `st.secrets["NOVELNEXUS_API_URL"]` (Streamlit Cloud secrets)
3. Falls back to `http://127.0.0.1:8000` (local dev only)

No localhost references in production code paths. `frontend/app.py` imports `API_BASE_URL` from `config` and uses it for all backend calls including Google OAuth (`{API_BASE_URL}/auth/google/authorize`).

### Streamlit secrets format

`frontend/.streamlit/secrets.toml` (create locally, do NOT commit):

```toml
NOVELNEXUS_API_URL = "https://novelnexus-api.onrender.com"
```

In Streamlit Cloud dashboard → App settings → Secrets, add the same key.

### Root requirements.txt

Verified sufficient for Streamlit Community Cloud — includes `streamlit>=1.57,<2.0` plus all backend dependencies the frontend imports (`fastapi`, `sqlalchemy`, `pydantic-settings`, `psycopg[binary]`, etc.).

---

## 7. Render Configuration

### Build command
```
pip install -r requirements-backend.txt
```

### Start command
```
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

### Health check path
```
/health
```

### Required environment variables (Render dashboard)

| Variable | Source |
|---|---|
| `DB_BACKEND` | Set to `postgresql` |
| `PG_USER` | Supabase → Settings → Database → pooler user (e.g. `postgres.fmeypwatcbarpselnsed`) |
| `PG_PASSWORD` | Supabase → Settings → Database → pooler password |
| `JWT_SECRET_KEY` | Generate: `openssl rand -hex 32` |
| `CORS_ALLOW_ORIGINS` | `https://<your-streamlit-app>.streamlit.app` |
| `DEBUG` | `release` |

### Optional environment variables

| Variable | Source |
|---|---|
| `PG_HOST` | `aws-0-ap-southeast-1.pooler.supabase.com` (default) |
| `PG_PORT` | `5432` (default) |
| `PG_DBNAME` | `postgres` (default) |
| `PG_SSLMODE` | `require` (default) |
| `PG_CONNECT_TIMEOUT` | `15` (default) |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Google Cloud Console (only for Google sign-in) |

### Not required (do not set)
`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` (MySQL-only); `OLLAMA_*`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`, `TAVILY_API_KEY` (optional AI, disabled by default).

---

## 8. Safe Git Files

### Safe to commit (modified)
```
backend/core/config.py
backend/services/query_preferences.py
backend/services/recommendation_scoring.py
backend/services/semantic_recommendation_service.py
frontend/config.py
requirements-backend.txt
```

### Safe to commit (new)
```
alembic/versions/0005_book_details.py
backend/core/database_postgres.py
runtime.txt
scripts/generate_catalog_sql.py
supabase/sql/catalog_seed_expansion.sql
supabase/sql/user_auth_mapping.sql
supabase/sql/rls_policies.sql
supabase/sql/rpc_functions.sql
supabase/sql/remote_verification.sql
frontend/.streamlit/config.toml
frontend/.streamlit/secrets.toml.example
```

### Do NOT commit
```
.env                          (real credentials — gitignored)
frontend/.streamlit/secrets.toml  (real Streamlit secrets)
data/                         (local catalog DB files — gitignored)
chroma_data/, models/fastembed/   (local AI cache — gitignored)
*.log                         (gitignored)
.kilo/                        (Kilo internal)
frontend-next/                (Next.js — not part of this deployment)
```

---

## 9. Remaining Manual Deployment Steps

1. **Create Render service** (`novelnexus-api`): Connect GitHub repo `zamanf975-bit/NovelNexus`, set build/start commands and env vars per §7. No `RENDER_API_KEY` available — manual dashboard setup required.

2. **Create Streamlit Community Cloud app**: Connect GitHub repo, entry point `frontend/app.py`, set `NOVELNEXUS_API_URL` in Secrets to the Render backend URL.

3. **Set `CORS_ALLOW_ORIGINS`** in Render dashboard to the Streamlit Cloud URL after it is known.

4. **Apply Supabase SQL** (manual, via Dashboard SQL Editor, with explicit approval):
   - `supabase/sql/user_auth_mapping.sql`
   - `supabase/sql/rls_policies.sql`
   - `supabase/sql/rpc_functions.sql`
   - `supabase/sql/catalog_seed_expansion.sql` (idempotent, validated on scratch PG)
   - Order: mapping → RLS → RPCs → catalog seed

5. **Enable semantic search (optional)**: Add `fastembed` + `chromadb` to `requirements-backend.txt`, set `semantic_recommendations_enabled = true`, run `reindex_embeddings()` once to warm the catalog.

### Blockers (external, no creds available)
- No `RENDER_API_KEY` — cannot create Render service programmatically
- No `SUPABASE_URL`/`SUPABASE_ANON_KEY`/`SUPABASE_SERVICE_ROLE_KEY` — cannot apply remote SQL or verify remote RLS
- No `PG_PASSWORD` in `.env` — cannot test against remote Supabase directly
- Remote Supabase SQL not applied — authenticated library exclusion and `fn_search_books` blocked until `user_auth_mapping` is applied