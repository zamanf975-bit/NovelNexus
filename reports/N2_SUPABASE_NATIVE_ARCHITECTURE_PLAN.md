# N5 — Supabase-Native Architecture Implementation Plan

**Project:** NovelNexus  
**Status:** PLAN — No production data changes. Supabase schema already at Alembic `0005_book_details` with 476 migrated rows.  
**Target:** Next.js → Vercel; PostgreSQL + Data API + Auth + Storage + Edge Functions → Supabase; $0 initial hosting cost.

---

## A. Direct Supabase Data API Replacement

These FastAPI endpoints map directly to Supabase Data API table operations. No server-side business logic required beyond RLS policies.

| FastAPI Endpoint | Supabase Replacement | Table | Access Level |
|-----------------|---------------------|-------|--------------|
| `GET /books/` | `supabase.from("books").select("*")` with filters | `books` | Public (read) |
| `GET /books/{id}` | `supabase.from("books").select("*").eq("id", id).single()` | `books` | Public (read) |
| `GET /genres` | `supabase.from("genres").select("*")` | `genres` | Public (read) |
| `GET /tags` | `supabase.from("tags").select("*")` | `tags` | Public (read) |
| `GET /themes` | `supabase.from("themes").select("*")` | `themes` | Public (read) |
| `GET /library/` | `supabase.from("user_library_entries").select("*, books(*)").eq("user_id", uid)` | `user_library_entries` | User-owned (RLS) |
| `GET /library/{id}` | `supabase.from("user_library_entries").select("*, books(*)").eq("id", id).eq("user_id", uid).single()` | `user_library_entries` | User-owned (RLS) |
| `GET /profile/` | `supabase.from("user_profiles").select("*").eq("user_id", uid).single()` | `user_profiles` | User-owned (RLS) |
| `GET /books/{id}/details` | `supabase.from("book_details").select("*").eq("book_id", id).single()` | `book_details` | Public (read) |

**Write operations** (library add/update/delete, profile save, book create) go through Edge Functions or PostgreSQL functions with SECURITY DEFINER, since Supabase Data API direct writes from the frontend would bypass business validation (duplicate detection, genre/create-if-missing logic).

---

## B. PostgreSQL Functions / RPC

Server-side functions invoked via `supabase.rpc("function_name", params)`. These run inside PostgreSQL, keep business logic data-layer, and avoid Edge Function limits for pure-SQL work.

### 1. `fn_get_recommendations(p_user_id int, p_limit int default 10)`

Deterministic recommendation ranking ported from `recommendation_service.py`:
- Loads user's preferred genres and reading preferences from `user_profiles` + `user_preferred_genres`
- Loads books NOT in user's library (`user_library_entries`)
- Applies `score_book()` logic in SQL: genre/theme/tag/tone/pacing/length matching
- Filters `content_to_avoid` from reading_preferences
- Sorts by score DESC, then evidence breadth, then book ID
- Returns top-N with matching_preferences, matching_genres, matching_evidence, explanation

**Why RPC:** Recommendation scoring is read-heavy, deterministic, and benefits from running inside PostgreSQL near the data. No external API calls.

### 2. `fn_search_books(p_query text, p_limit int default 20, p_user_id int default null)`

Full-text search across `books.title`, `books.author`, `books.description` using PostgreSQL `to_tsvector` / `plainto_tsquery`. Optional `p_user_id` joins `user_library_entries` to attach personal status. Returns books with optional personal status.

**Why RPC:** Full-text search is native to PostgreSQL; no need to fetch all books to the Edge Function for filtering.

### 3. `fn_get_user_library(p_user_id int)`

Returns user's library entries with joined book details, ordered by `date_added DESC`. Includes book genres/themes/tags via junction tables.

**Why RPC:** Single optimized query replacing multiple round-trips.

### 4. `fn_create_book(p_title, p_author, p_description, p_source, p_external_id, p_cover_url, p_tone, p_pacing, p_length_category, p_status, p_genres text[], p_themes text[], p_tags text[])`

SECURITY DEFINER function that:
- Checks for duplicate (title + author) within source
- Checks external_id uniqueness
- Inserts into `books`
- Creates/gets genre/theme/tag terms (slug-normalized)
- Inserts junction rows
- Optionally creates `user_library_entries` row if p_status provided

**Why RPC:** Encapsulates duplicate detection and term creation logic that the frontend shouldn't implement directly.

---

## C. Edge Functions to Implement

TypeScript/Deno functions deployed to Supabase Edge Functions. Used for external API calls, authentication, and complex business logic that can't be pure SQL.

### 1. `edge-auth-verify` — Existing-password authentication

**Purpose:** Verify existing Argon2 password hashes against `users.hashed_password` column, then issue a Supabase Auth session.

**Input:** `{ email, password }`  
**Logic:**
1. Look up user in `users` table by email (service-role key, server-side only)
2. Verify `pwdlib`/argon2 hash against `users.hashed_password` — port the Python verification logic to TypeScript (or call a verification helper)
3. If valid, create Supabase Auth session via `supabase.auth.admin.generateLink` or set session cookie
4. Return `{ access_token, refresh_token, user }`

**Preserves:** Existing Argon2 password hashes are not invalidated. Users log in with current passwords.

### 2. `edge-google-oauth-callback` — Google OAuth completion

**Purpose:** Handle Google Authorization Code flow callback.

**Input:** `{ code, state }`  
**Logic:**
1. Validate CSRF state cookie
2. Exchange code for Google ID token via Google OAuth token endpoint (server-side, client secret never exposed)
3. Verify Google ID token signature/issuer/audience/expiry
4. Look up or create user in `users` table by `google_sub`
5. If email matches existing password account → refuse auto-link (existing policy)
6. Create Supabase Auth user + profile if new
7. Return Supabase Auth session

**Preserves:** Existing account-linking policy (no auto-link on email match, takeover-safe).

### 3. `edge-royalroad-import` — Royal Road metadata import

**Purpose:** Scrape Royal Road metadata and create a book.

**Input:** `{ url }`  
**Logic:**
1. Fetch Royal Road page (server-side fetch)
2. Parse title, author, description, cover URL, genres/tags
3. Call `fn_create_book` RPC to insert with duplicate detection
4. Return created book

**Preserves:** Existing Royal Road import endpoint behavior. API key stays server-side.

### 4. `edge-recommendations-search` — Hybrid recommendation search

**Purpose:** One-shot catalog search with Tavily/OpenLibrary fallback.

**Input:** `{ query, limit, user_id }`  
**Logic:**
1. Call `fn_get_recommendations` RPC for deterministic ranking
2. If `semantic_recommendations_enabled`, attempt Tavily/OpenLibrary discovery (server-side fetch)
3. Merge and dedupe results
4. Return ranked list

**Edge limits note:** Tavily search and OpenLibrary calls are external HTTP fetches. Edge Functions have ~30s CPU timeout and memory limits. If Tavily calls exceed limits, degrade to deterministic fallback (existing behavior already degrades gracefully).

---

## D. Authentication Migration to Supabase Auth

### Strategy: Dual-path migration (existing users keep passwords; new users use Supabase Auth)

| User Type | Migration Approach |
|-----------|-------------------|
| Existing password users | Login via `edge-auth-verify` → creates Supabase Auth user on first successful verify |
| Existing Google users | Login via `edge-google-oauth-callback` → Supabase Auth user linked by `google_sub` |
| New registrations | Supabase Auth signup (`signUp`) + profile row via `fn_create_profile` RPC |

### Password hash preservation

Existing `users.hashed_password` contains pwdlib/argon2 hashes. These are **opaque strings** — they remain in the `users` table. The `edge-auth-verify` function verifies against them using a TypeScript argon2 implementation (or by calling a verification microservice). Once verified, a Supabase Auth session is issued. Passwords are never re-hashed or invalidated.

### Frontend authentication changes

| Current (FastAPI JWT) | Target (Supabase Auth) |
|----------------------|----------------------|
| `localStorage.setItem("novelnexus.access_token", token)` | `supabase.auth.signInWithPassword({ email, password })` |
| `Authorization: Bearer <token>` header on each request | Supabase client automatically attaches session token |
| `GET /auth/me` to validate session | `supabase.auth.getUser()` |
| Custom `AuthProvider` context | Supabase `AuthProvider` + `useAuth` hook from `@supabase/auth-helpers-react` |
| Google OAuth: backend authorize → callback → session code → exchange | Supabase `signInWithOAuth({ provider: "google" })` |

### Required frontend env var
- `NEXT_PUBLIC_SUPABASE_URL` — Supabase project URL
- `NEXT_PUBLIC_SUPABASE_ANON_KEY` — Supabase anon key (public, safe for frontend)

---

## E. Features That Cannot Safely Run on Edge Functions

| Feature | Reason | Mitigation |
|---------|--------|------------|
| LLM reranking (Groq/OpenRouter) | External LLM API calls; Edge Functions have ~30s CPU timeout; streaming responses not supported | Keep as optional server-side (Render/Vercel serverless) or disable in MVP |
| CrewAI agentic discovery | Heavy Python dependencies (crewai, litellm); cannot run in Deno Edge | Disable in MVP; deterministic fallback remains |
| Chroma vector search | Requires persistent ChromaDB instance; pgvector in Supabase could replace but needs vector column + extension | pgvector extension on Supabase + `fn_similarity_search` RPC (post-MVP) |
| Tavily deep research (>30s) | Multiple sequential Tavily API calls may exceed Edge timeout | Degrade to deterministic fallback with message |

---

## F. RLS Policy Design

| Table | Policy | Condition |
|-------|--------|-----------|
| `books` | SELECT (public) | `true` |
| `genres` | SELECT (public) | `true` |
| `tags` | SELECT (public) | `true` |
| `themes` | SELECT (public) | `true` |
| `book_details` | SELECT (public) | `true` |
| `user_profiles` | SELECT/INSERT/UPDATE/DELETE | `auth.uid() = user_id` |
| `user_library_entries` | SELECT/INSERT/UPDATE/DELETE | `auth.uid() = user_id` |
| `user_preferred_genres` | SELECT/INSERT/DELETE | `auth.uid() = user_id` (via profile join) |
| `users` | SELECT (public, limited columns) | `true` (id, username only; no hashed_password) |
| `users` | SELECT/UPDATE (self) | `auth.uid() = id` |

Service-role key (server-side only) bypasses RLS for Edge Functions.

---

## Implementation Order (lowest risk first)

1. **RLS policies** — Prepare SQL file (read-only preparation; execute after approval)
2. **PostgreSQL functions** — Prepare `fn_get_recommendations`, `fn_search_books`, `fn_get_user_library`, `fn_create_book` SQL (not executed yet)
3. **Supabase client config** — Frontend `@supabase/supabase-js` initialization
4. **Edge Function stubs** — `edge-auth-verify`, `edge-google-oauth-callback` TypeScript skeletons
5. **Frontend auth migration** — Replace custom `AuthProvider` with Supabase Auth client

Production data is **not** touched in this phase. All SQL and Edge Function code is prepared as files for review before execution.
