# N2 PostgreSQL Compatibility Report

**Project:** NovelNexus  
**Step:** N2 Step 2 — PostgreSQL Schema Compatibility Assessment  
**Status:** READ-ONLY assessment complete. No database writes performed.  
**Date:** 2026-12-21

---

## 1. Executive Summary

The NovelNexus application schema is fully compatible with PostgreSQL via SQLAlchemy's dialect abstraction. The MySQL schema consists of 13 tables matching the SQLAlchemy model definitions exactly, with all 5 Alembic migrations applied (current version: `0005_book_details`). The only code change required to target PostgreSQL is the SQLAlchemy driver string in `backend/core/database.py` (`mysql+pymysql` → `postgresql+psycopg`) and removal of the MySQL-specific `charset="utf8mb4"` query parameter. No schema, data, or application configuration files were modified.

---

## 2. N2 Step 1 Connection Test Result (Reference)

Supabase PostgreSQL connectivity was verified in N2 Step 1:

| Item | Value |
|------|-------|
| Host | aws-0-ap-southeast-1.pooler.supabase.com |
| Port | 5432 |
| Database | postgres |
| User | postgres |
| SSL mode | require |
| Driver | psycopg 3.3.10 (binary) |
| PostgreSQL version | 17.12 |
| Connection latency | 117.61 ms |
| Result | PASS |
| Temp script | Deleted |

---

## 3. Actual MySQL Schema Inventory

Source: live read-only inspection of the existing MySQL database `novelNexus_db` (host `localhost:3306`, user `novelnexus_app`). Credentials not disclosed.

**Alembic version:** `0005_book_details` (all 5 migrations applied)

### Table inventory (13 tables)

| Table | Row Count | Primary Key | Foreign Keys |
|-------|-----------|-------------|--------------|
| users | 13 | id | none |
| user_profiles | 6 | user_id | users.id (CASCADE) |
| books | 49 | id | none |
| book_details | 46 | book_id | books.id (CASCADE) |
| genres | 18 | id | none |
| tags | 8 | id | none |
| themes | 89 | id | none |
| book_genres | 70 | (book_id, genre_id) | books.id, genres.id (CASCADE) |
| book_tags | 49 | (book_id, tag_id) | books.id, tags.id (CASCADE) |
| book_themes | 120 | (book_id, theme_id) | books.id, themes.id (CASCADE) |
| user_library_entries | 1 | (user_id, book_id) | users.id, books.id (CASCADE) |
| user_preferred_genres | 7 | (user_id, genre_id) | user_profiles.user_id, genres.id (CASCADE) |
| alembic_version | 1 | version_num | none |

### Column-level detail

**users**
| Column | Type | Null | Key | Default | Extra |
|--------|------|------|-----|---------|-------|
| id | int | NO | PRI | — | auto_increment |
| username | varchar(50) | NO | UNI | — | |
| email | varchar(255) | NO | UNI | — | |
| hashed_password | varchar(255) | NO | | — | |
| is_active | tinyint(1) | NO | | — | |
| created_at | datetime | NO | | now() | DEFAULT_GENERATED |
| google_sub | varchar(255) | YES | UNI | — | |
| auth_provider | varchar(20) | NO | | password | |

**user_profiles**
| Column | Type | Null | Key | Default | Extra |
|--------|------|------|-----|---------|-------|
| user_id | int | NO | PRI | — | |
| display_name | varchar(100) | YES | | — | |
| bio | text | YES | | — | |
| preferred_language | varchar(10) | NO | | — | |
| created_at | datetime | NO | | now() | DEFAULT_GENERATED |
| updated_at | datetime | NO | | now() | DEFAULT_GENERATED |
| reading_preferences | json | YES | | — | |

**books**
| Column | Type | Null | Key | Default | Extra |
|--------|------|------|-----|---------|-------|
| id | int | NO | PRI | — | auto_increment |
| title | varchar(255) | NO | MUL | — | |
| author | varchar(255) | YES | | — | |
| description | text | YES | | — | |
| source | varchar(100) | NO | MUL | — | |
| external_id | varchar(255) | YES | | — | |
| cover_url | varchar(500) | YES | | — | |
| status | varchar(30) | YES | | — | |
| created_at | datetime | NO | | now() | DEFAULT_GENERATED |
| updated_at | datetime | NO | | now() | DEFAULT_GENERATED |
| tone | varchar(60) | YES | | — | |
| pacing | varchar(20) | YES | | — | |
| length_category | varchar(20) | YES | | — | |

**book_details**
| Column | Type | Null | Key | Default | Extra |
|--------|------|------|-----|---------|-------|
| book_id | int | NO | PRI | — | |
| canonical_url | varchar(500) | YES | | — | |
| metadata_url | varchar(500) | YES | | — | |
| protagonist_gender | varchar(20) | YES | | — | |
| protagonist_characteristics | text | YES | | — | |
| power_system | text | YES | | — | |
| publication_status | varchar(30) | YES | | — | |
| original_language | varchar(60) | YES | | — | |
| platform | varchar(60) | YES | | — | |
| alternative_titles | json | YES | | — | |
| seed_work_id | varchar(100) | YES | UNI | — | |
| verification_status | varchar(30) | YES | | — | |
| confidence | varchar(20) | YES | | — | |
| verified_at | date | YES | | — | |

**genres / tags / themes** (identical structure)
| Column | Type | Null | Key | Default | Extra |
|--------|------|------|-----|---------|-------|
| id | int | NO | PRI | — | auto_increment |
| name | varchar(80) | NO | UNI | — | |
| slug | varchar(100) | NO | UNI | — | |
| created_at | datetime | NO | | now() | DEFAULT_GENERATED |

**Association tables** (book_genres, book_tags, book_themes, user_preferred_genres)
Composite PK on (entity_id, related_id), both NOT NULL, with individual indexes on the related_id column. All FKs use ON DELETE CASCADE.

**user_library_entries**
| Column | Type | Null | Key | Default | Extra |
|--------|------|------|-----|---------|-------|
| user_id | int | NO | PRI | — | |
| book_id | int | NO | PRI | — | |
| status | varchar(30) | NO | | Want to Read | |
| rating | smallint | YES | | — | |
| chapters_read | int | YES | | — | |
| date_added | datetime | NO | | now() | DEFAULT_GENERATED |
| updated_at | datetime | NO | | now() | DEFAULT_GENERATED |
| personal_notes | text | YES | | — | |

Check constraints: `status IN (...)`, `rating IS NULL OR rating BETWEEN 1 AND 5`, `chapters_read IS NULL OR chapters_read >= 0`.

---

## 4. SQLAlchemy / Alembic Inventory

### ORM models (source of truth)

| File | Class | Table |
|------|-------|-------|
| database/models/user.py | User | users |
| database/models/user_profile.py | UserProfile | user_profiles |
| database/models/book.py | Book | books |
| database/models/book_details.py | BookDetails | book_details |
| database/models/library.py | ReadingStatus (Enum), UserLibraryEntry, Genre, UserPreferredGenre | user_library_entries, genres, user_preferred_genres |
| database/models/catalog_metadata.py | Theme, Tag + book_genres/book_themes/book_tags Table objects | themes, tags + 3 association tables |

### Alembic migrations (5 total, all applied)

| Revision | File | Description |
|--------|------|-------------|
| 0001_baseline | 0001_existing_schema_baseline.py | users, user_profiles, books (baseline) |
| 0002_library_preferences | 0002_library_and_preferences.py | reading_preferences column, genres, user_preferred_genres, user_library_entries |
| 0003_structured_book_metadata | 0003_structured_book_metadata.py | tone/pacing/length_category columns, themes, tags, 3 book association tables |
| 0004_google_auth | 0004_google_auth.py | google_sub, auth_provider columns on users |
| 0005_book_details | 0005_book_details.py | book_details table |

All migrations use SQLAlchemy generic types (`sa.Integer`, `sa.String`, `sa.Text`, `sa.DateTime`, `sa.JSON`, `sa.Boolean`, `sa.SmallInteger`, `sa.Date`) and are dialect-agnostic. All `downgrade()` functions raise `RuntimeError` (non-reversible by design).

### Database configuration

**backend/core/database.py:**
- `drivername="mysql+pymysql"` — **MySQL-specific; must change to `postgresql+psycopg`**
- `query={"charset": "utf8mb4"}` — **MySQL-specific; PostgreSQL uses UTF-8 by default, remove**
- `pool_pre_ping=True`, `hide_parameters=True` — compatible with PostgreSQL
- Engine created via `URL.create()` from `backend.core.config.settings`

**backend/core/config.py (pydantic-settings, reads `.env`):**
- `db_host`, `db_port`, `db_name`, `db_user`, `db_password` — generic, no MySQL-specific values
- No MySQL driver references

### Raw SQL / database-specific functions

Only two `text("SELECT 1")` calls exist (health checks in `backend/main.py:85` and `backend/core/database.py:44`). These are database-agnostic. No MySQL-specific SQL functions, stored procedures, or raw DDL found in the application code.

---

## 5. MySQL-to-PostgreSQL Compatibility Matrix

| Feature | MySQL (current) | PostgreSQL (target) | Compatibility | Notes |
|---------|-----------------|---------------------|---------------|-------|
| Driver | mysql+pymysql | postgresql+psycopg | Change required | Update `database.py` drivername |
| Charset | utf8mb4 (query param) | UTF-8 (default, built-in) | Change required | Remove `charset` query param |
| Integer PK | INT AUTO_INCREMENT | INT + sequence (SERIAL/IDENTITY) | Compatible | SQLAlchemy `autoincrement=True` handles both |
| Boolean | TINYINT(1) | BOOLEAN | Compatible | SQLAlchemy `Boolean` maps appropriately per dialect |
| String | VARCHAR(n) | VARCHAR(n) | Compatible | Identical |
| Text | TEXT | TEXT | Compatible | Identical |
| DateTime | DATETIME | TIMESTAMP / TIMESTAMPTZ | Compatible | SQLAlchemy `DateTime` maps appropriately |
| Date | DATE | DATE | Compatible | Identical |
| JSON | JSON | JSON / JSONB | Compatible | SQLAlchemy `JSON` type; consider JSONB for PostgreSQL |
| SmallInteger | SMALLINT | SMALLINT | Compatible | Identical |
| Default now() | DEFAULT CURRENT_TIMESTAMP | DEFAULT now() | Compatible | `sa.func.now()` renders correctly per dialect |
| onupdate now() | ORM-level (Python) | ORM-level (Python) | Compatible | SQLAlchemy handles client-side |
| Unique constraints | Supported | Supported | Compatible | Identical semantics |
| Check constraints | Supported | Supported | Compatible | Identical syntax via SQLAlchemy |
| Foreign keys | ON DELETE CASCADE | ON DELETE CASCADE | Compatible | Identical |
| Composite PK | Supported | Supported | Compatible | Identical |
| Indexes | BTREE | BTREE | Compatible | Identical |
| Alembic migrations | Generic types | Generic types | Compatible | No migration changes needed |
| SSL | Not configured locally | `sslmode=require` | Configurable | Connection string parameter |

### MySQL-specific features requiring conversion

1. **Driver string:** `mysql+pymysql` → `postgresql+psycopg` in `backend/core/database.py:11`
2. **Charset query param:** `{"charset": "utf8mb4"}` → remove (PostgreSQL uses UTF-8 natively)
3. **TINYINT(1) for boolean:** The `is_active` column is `tinyint(1)` in MySQL but declared as `Boolean` in SQLAlchemy. PostgreSQL will use `BOOLEAN`. No code change needed; SQLAlchemy dialect handles it.
4. **AUTO_INCREMENT → IDENTITY/SERIAL:** SQLAlchemy's `autoincrement=True` (default on Integer PK) handles both dialects. No code change needed.

### Type differences summary

| SQLAlchemy type | MySQL DDL | PostgreSQL DDL |
|-----------------|-----------|----------------|
| Integer (PK) | INT AUTO_INCREMENT | INT (sequence-backed) |
| String(n) | VARCHAR(n) | VARCHAR(n) |
| Text | TEXT | TEXT |
| DateTime | DATETIME | TIMESTAMP (without tz by default) |
| Boolean | TINYINT(1) | BOOLEAN |
| JSON | JSON | JSON (or JSONB with dialect option) |
| SmallInteger | SMALLINT | SMALLINT |
| Date | DATE | DATE |

---

## 6. Data Preservation Strategy

All data is stored in MySQL as standard SQL types with integer primary keys and foreign-key relationships. No MySQL-specific data types (ENUM, SET, BLOB, spatial, etc.) are used. Preservation strategy:

### 6.1 Preserved items

| Data category | Tables | Preservation notes |
|---------------|--------|-------------------|
| User accounts (passwords) | users | `hashed_password` (pwdlib/argon2) is an opaque string — copy verbatim. `auth_provider`, `google_sub` preserved. |
| User profiles | user_profiles | `reading_preferences` (JSON), `preferred_language`, `display_name`, `bio` preserved. |
| Personal libraries | user_library_entries | `status`, `rating`, `chapters_read`, `date_added`, `personal_notes`, `user_id`/`book_id` FKs preserved. |
| Book catalog | books | All columns preserved including legacy `status`, `tone`, `pacing`, `length_category`, `source`, `external_id`. |
| Book details/provenance | book_details | All 15 columns preserved including `seed_work_id`, `alternative_titles` (JSON), `confidence`, `verified_at`. |
| Genres / Themes / Tags | genres, themes, tags | `name`, `slug` preserved. Unique constraints maintained. |
| Book-category mappings | book_genres, book_tags, book_themes | Composite (book_id, X_id) mappings preserved. |
| User genre preferences | user_preferred_genres | (user_id, genre_id) mappings preserved. |
| Alembic version | alembic_version | `version_num = '0005_book_details'` preserved for migration continuity. |

### 6.2 IDs and relationships

All primary and foreign keys are integers. IDs must be preserved exactly to maintain referential integrity across tables. Recommended approach:

1. Disable identity insert temporarily (PostgreSQL: `ALTER TABLE ... ALTER COLUMN id ...` or use `INSERT ... WITH (identity_insert)` equivalent via `setval` on sequences after bulk insert).
2. Insert parent tables first (users, genres, tags, themes, books), then child/reference tables (profiles, book_details, library entries, association tables, user_preferred_genres), respecting FK order.
3. After data load, reset each sequence with `setval('table_id_seq', max(id))` so future inserts use correct next values.

### 6.3 Migration ordering (dependency order)

1. `users` (no dependencies)
2. `genres`, `tags`, `themes` (no dependencies)
3. `books` (no dependencies; referenced by others)
4. `user_profiles` (depends on users)
5. `book_details` (depends on books)
6. `user_library_entries` (depends on users, books)
7. `user_preferred_genres` (depends on user_profiles, genres)
8. `book_genres`, `book_tags`, `book_themes` (depend on books + genres/tags/themes)

Reverse order for rollback.

### 6.4 Authentication preservation

Existing FastAPI authentication (email/password with pwdlib argon2 hashes + JWT HS256 tokens) is preserved. Supabase Auth is **not** required and should not be enabled. Google Sign-In (`google_sub`, `auth_provider`) continues to work via the existing OAuth flow. Password hashes are opaque strings and copy verbatim between databases.

---

## 7. Required Code Changes

Only one file requires modification to switch from MySQL to PostgreSQL:

### `backend/core/database.py`

Change lines 10–18:

```python
# Before (MySQL):
database_url = URL.create(
    drivername="mysql+pymysql",
    username=settings.db_user,
    password=settings.db_password,
    host=settings.db_host,
    port=settings.db_port,
    database=settings.db_name,
    query={"charset": "utf8mb4"},
)

# After (PostgreSQL):
database_url = URL.create(
    drivername="postgresql+psycopg",
    username=settings.db_user,
    password=settings.db_password,
    host=settings.db_host,
    port=settings.db_port,
    database=settings.db_name,
)
```

Remove `query={"charset": "utf8mb4"}` (PostgreSQL uses UTF-8 natively).

### No changes required

| Area | Reason |
|------|--------|
| SQLAlchemy models | All types are generic/dialect-agnostic |
| Alembic migrations | All use generic SQLAlchemy types |
| API routes/services | All use SQLAlchemy ORM, no raw MySQL SQL |
| `backend/core/security.py` | JWT/password hashing independent of database |
| `backend/core/config.py` | DB settings are generic host/port/name/user/password |
| Alembic `env.py` | `render_as_batch` only applies to SQLite |
| Frontend (Next.js) | Calls backend API, database-agnostic |

### Optional PostgreSQL optimizations (not required for compatibility)

- Consider `JSONB` instead of `JSON` for `reading_preferences` and `alternative_titles` columns (better indexing/storage in PostgreSQL). This is a model-level change using SQLAlchemy's `JSON` with PostgreSQL dialect, or `JSONB` via `sqlalchemy.dialects.postgresql`.
- Consider `TIMESTAMPTZ` for `created_at`/`updated_at` columns if timezone-aware timestamps are desired. SQLAlchemy `DateTime` defaults to `TIMESTAMP` without tz in PostgreSQL.

---

## 8. Migration Dependency / Order Plan

```
Phase 1: Schema
  - Create all 13 tables in dependency order (parents before children)
  - Create all indexes, unique constraints, check constraints, FKs
  - Set sequences to correct values after data load

Phase 2: Data (read from MySQL, write to PostgreSQL)
  1. users
  2. genres, tags, themes
  3. books
  4. user_profiles
  5. book_details
  6. user_library_entries
  7. user_preferred_genres
  8. book_genres, book_tags, book_themes

Phase 3: Post-load
  - Reset all ID sequences via setval()
  - Verify row counts match MySQL
  - Verify FK integrity
  - Run application against PostgreSQL
```

### Dependency risks

- **books → user_library_entries, book_details, book_genres, book_tags, book_themes:** `books` must be loaded before all referencing tables.
- **users → user_profiles, user_library_entries:** `users` must be loaded first.
- **genres/tags/themes → book association tables:** category tables must be loaded before association tables.
- **user_profiles → user_preferred_genres:** profiles must be loaded before user genre preferences.
- **CASCADE deletes:** All FKs use `ON DELETE CASCADE`, so deletion order matters only if cleaning up partial loads.

---

## 9. Supabase-Specific Considerations

| Consideration | Assessment |
|---------------|------------|
| PostgreSQL version | Supabase runs PostgreSQL 17 (verified: 17.12) — fully compatible |
| pgvector extension | Available on Supabase Free. No vector columns currently in schema; can be added later if semantic search requires it |
| Connection pooling | Supabase Shared Pooler (session mode, port 5432) — compatible with psycopg and SQLAlchemy `pool_pre_ping=True` |
| SSL | `sslmode=require` — supported by psycopg |
| Supabase Auth | **Not required.** Existing FastAPI authentication (pwdlib + JWT) is preserved. No changes to auth flow. |
| Row-level security (RLS) | Not used by application. Can be enabled later if desired, but not required for migration. |
| Database user | Connect as `postgres` (superuser) or create a dedicated app user with limited privileges |
| $0 tier limits | Supabase Free tier: 500 MB database, sufficient for current data (~13 users, 49 books) |

---

## 10. Risks and Unresolved Questions

### Risks

1. **Driver change not yet tested:** The `postgresql+psycopg` driver change in `database.py` has not been tested against the live application. Test required before cutover.
2. **JSON vs JSONB:** MySQL `JSON` columns map to SQLAlchemy `JSON`, which renders as `JSON` in PostgreSQL. If JSONB-specific features (indexing, containment operators) are needed later, a model change to `JSONB` and a migration would be required.
3. **DATETIME vs TIMESTAMPTZ:** SQLAlchemy `DateTime` renders as `TIMESTAMP` (no timezone) in PostgreSQL by default. If the application relies on timezone-aware timestamps, `TIMESTAMPTZ` should be used.
4. **TINYINT(1) → BOOLEAN:** The `is_active` column is `tinyint(1)` in MySQL but `Boolean` in SQLAlchemy. PostgreSQL will store it as `BOOLEAN`. Application code treats it as boolean already, so no impact expected.

### Unresolved questions

1. **Connection string management:** How will the PostgreSQL connection string (host, port, db, user, password) be injected into the application at deployment time (Render)? `.env` must not be modified per preservation rules — environment variables or Render's environment config should be used instead.
2. **SSL mode configuration:** The connection will need `sslmode=require` for Supabase. This can be passed via the SQLAlchemy URL query parameters or connect args.
3. **Alembic migration baseline on PostgreSQL:** The `alembic_version` table with `version_num = '0005_book_details'` should be created on PostgreSQL to mark migrations as already applied, avoiding re-running migrations against already-existing tables.
4. **pgvector need:** Unclear whether semantic search will use pgvector. If so, a new migration adding a vector column and enabling the `vector` extension will be needed (post-N2).

---

## 11. Confirmation

**No database writes or schema changes occurred during this assessment.**

- The MySQL database was inspected read-only only (SHOW TABLES, DESCRIBE, SHOW INDEX, SELECT COUNT, information_schema queries).
- No CREATE, INSERT, UPDATE, DELETE, DROP, or ALTER statements were executed.
- No tables, schemas, extensions, or migration objects were created in Supabase.
- No `.env`, `.env.example`, requirements files, or application configuration were modified.
- No existing source files were edited.
- No Git operations (commit, push, reset, stash) were performed.
- No credentials (passwords, API keys, connection strings) are disclosed in this report.
- Temporary scripts (connectivity test and MySQL inspector) were created outside the repository and have been deleted.

This report is complete. No implementation or migration has begun. Awaiting approval to proceed to N2 Step 3.
