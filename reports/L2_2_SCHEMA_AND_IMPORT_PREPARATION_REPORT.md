# Phase L2.2 — Schema Migration and Controlled Seed Import Preparation Report

Date: 2026-12-10
Approved decisions applied: Option B (`book_details` 1:1 table); Iron Prince → `Science Fiction` only; The Perfect Run → `Urban Fantasy` only; no `Progression Fantasy` added.
Boundary honored: code, tests, and the Alembic migration **file** were implemented; the migration was **NOT executed** against the real database and **no seed records were imported or written anywhere**. The only real-DB contact was read-only SELECTs (catalog snapshot + importer dry-run, rolled back). No `.env` access, no live/metered calls, no commit/push.

**Status: EXECUTED 2026-12-11 (see §10 addendum). Originally: PREPARED, stopped before migration/import awaiting explicit approval.**

## 1. Files changed

New:
- `database/models/book_details.py` — `BookDetails` model (§3)
- `alembic/versions/0005_book_details.py` — migration creating the table (§2) — **file only, not executed**
- `backend/services/seed_import.py` — idempotent importer: `plan_import` (SELECT-only), `apply_import` (one explicit transaction), `import_seed`, `load_seed_records`
- `scripts/import_seed_catalog.py` — CLI; **dry-run by default**, `--execute` required to write; refuses (exit 3) if `book_details` is missing
- `tests/test_l2_seed_import.py` — 21 tests (§6)

Modified:
- `database/models/book.py` — optional `Book.details` relationship (uselist=False, cascade all/delete-orphan)
- `database/models/__init__.py`, `alembic/env.py` — register `BookDetails` (env.py import list is how Alembic sees models; following existing convention)

Unchanged: seed dataset `data/catalog_seed_50.json` (read-only input), all existing tables/models/queries, frontend, L1/L2.1 code paths. Disposable dry-run artifacts live in temp only.

## 2. Migration design (`0005_book_details`, revises `0004_google_auth`)

Verified chain before authoring: `0001 → 0002 → 0003 → 0004_google_auth (head)`. The new revision `0005_book_details` follows the established file conventions (explicit `revision`/`down_revision`, `op.create_table`, named constraints/indexes).

- `upgrade`: create `book_details` only — `book_id` PK/FK `books.id ON DELETE CASCADE`; all provenance columns nullable; `alternative_titles` as MySQL `JSON`; `CHECK (confidence IS NULL OR confidence IN ('high','medium','low'))` (`ck_book_details_confidence`); unique index `ix_book_details_seed_work_id` on `seed_work_id`.
- Index justification: the `seed_work_id` unique index backs provenance lookup and idempotent re-import joins, and makes a duplicate details row for the same seed record a hard database error. No indexes on platform/status/language: low cardinality, no current query needs them.
- `downgrade`: drop index + table only. No existing table/data is altered by either direction; existing books simply have no `book_details` row.
- The migration was exercised **only** against throwaway SQLite files by the pre-existing `tests/test_migrations.py` (upgrade-to-head), never against the real MySQL database.

## 3. Schema and relationship details

`book_details` columns (all nullable except PK): `canonical_url` VARCHAR(500), `metadata_url` VARCHAR(500), `protagonist_gender` VARCHAR(20), `protagonist_characteristics` TEXT, `power_system` TEXT, `publication_status` VARCHAR(30), `original_language` VARCHAR(60), `platform` VARCHAR(60), `alternative_titles` JSON, `seed_work_id` VARCHAR(100), `verification_status` VARCHAR(30), `confidence` VARCHAR(20) + CHECK, `verified_at` DATE. Lengths follow existing conventions (URLs 500 like `cover_url`; status 30 like legacy `status`; language/platform 60 like `tone`); seed maxima observed: URLs 41, power_system 93, protagonist_characteristics 175.

Relationships: `Book.details` (optional 1:1, `cascade="all, delete-orphan"`) ↔ `BookDetails.book`. Deletion cascades at ORM level and DB level (`ON DELETE CASCADE`, matching the existing association tables) — both paths tested. Confidence data type: the seed stores strings (`high` ×37, `medium` ×9 among verified; verified_at all `2026-12-10`), hence VARCHAR + CHECK rather than numeric, and the importer validates membership before insert (invalid → per-record `error`, never coerced). Unknowns are preserved verbatim (`"unknown"` strings stay `"unknown"`; nothing manufactured, nothing null-coerced).

## 4. Importer behavior (`seed_import` + CLI)

Mapping reuses the approved `seed_catalog_mapping` exactly: `source="open_library"`, `external_id` = final OL work-key segment, reserved-prefix tag encoding, alias-canonicalized themes, explicit genre overrides (`iron-prince → Science Fiction`, `the-perfect-run → Urban Fantasy` — the only overrides in the constant; pinned by test, incl. absence of `Progression Fantasy`).

Per-record dispositions, reported separately in the summary and per-record output:
- `inserted` — new `(open_library, external_id)` book + terms (get-or-create by slug via the existing `book_service._get_or_create_terms`, so no duplicate genres/themes/tags) + details row.
- `already_present` (skipped) — identical book fields, term sets, and details values found.
- `details_backfilled` (updated) — identical book exists without a details row; **only** the details row is created; book fields never modified.
- `conflict` — same `(source, external_id)` with differing mapped content (differing fields listed), or a same-work book under another source (e.g. manual) via `work_dedupe.same_work`. Never overwritten, never backfilled, manual records never touched.
- `error` — fails `BookCreate` validation, confidence vocabulary, or `verified_at` parsing.
- `excluded_partial` (skipped) — `verification_status != "verified"`; the 4 partials are counted and never planned for insert.

Manual-curation policy: the importer only ever writes within the `open_library` namespace keyed by OL external_id; identical-content matches are skips, differing matches are conflicts. There is no code path that updates an existing book’s fields.

## 5. Idempotency and rollback guarantees

- **Idempotent:** identity is `(source="open_library", external_id)` for books plus slug-per-term get-or-create plus `seed_work_id` unique index for details. Second run over identical state yields `already_present` for all 46 and creates nothing (test-verified down to term/details row counts). Apply-time re-check closes plan→apply races.
- **Rollback:** apply runs in **one explicit transaction, all-or-nothing**. Any unexpected failure (including commit) rolls back the entire batch and re-raises; because import is idempotent, the operator fixes the cause and re-runs. Pre-flight refuses before any write if `book_details` is missing.
- Design note (found by failing test, fixed by redesign): per-record SAVEPOINT isolation was implemented first and **rejected** — on SQLite/pysqlite a savepoint issued before the driver’s implicit BEGIN becomes the outermost transaction and its RELEASE silently commits, defeating rollback (reproduced minimally, independent of importer code). All-or-nothing semantics are driver-proof; per-record *validation* isolation (a bad record doesn’t block good ones) is preserved at plan stage.
- Seed file is read-only input; importer never mutates it.

## 6. Test results

New `tests/test_l2_seed_import.py` (21 tests, isolated SQLite via existing `test_engine` fixture): nullable-optional relationship, details round-trip (+ `book` back-reference), ORM-level and raw-SQL FK cascade, `(source, external_id)` uniqueness, confidence CHECK, `seed_work_id` unique index, insert incl. provenance values + JSON alternative titles + encoded tags, **idempotent second run changes no row counts**, dry-run writes nothing, same-key conflict not overwritten, cross-source same-work conflict leaves manual book untouched, details-only backfill, partial exclusion, invalid-record error isolation, commit-failure full rollback, missing-table pre-flight refusal, explicit genre overrides (incl. no `Progression Fantasy`), unknown-metadata verbatim preservation, existing manual catalog compatibility, seed loader shapes.

Full suite: **502 passed** (481 prior + 21 new), 0 failed — including pre-existing `test_migrations.py`, which upgrades throwaway SQLite databases to head (thereby executing revision 0005 in tests only) and confirms existing-schema compatibility.

## 7. Dry-run results (real database, read-only — verified baseline first)

Catalog baseline verified by direct read-only snapshot (not assumed): **3 books** (`SKY PRIDE` royalroad id 1, `Sky Pride` manual id 7, `Cradle` manual id 8), 5 genres, 0 themes, 0 tags.

Importer dry-run (`scripts/import_seed_catalog.py`, default mode; SQL log shows SELECT/DESCRIBE + ROLLBACK only):

| Outcome | Count |
|---|---|
| Total seed records | 50 |
| Would insert (verified, ready) | **46** |
| Already present | 0 |
| Details backfill | 0 |
| Conflicts (existing-record collisions / internal duplicates) | **0** |
| Errors | 0 |
| Excluded partials | **4** (A Deadly Education, Mother of Learning, Shadow Slave Book 1, The Three-Body Problem) |
| `book_details` table exists | **false** (expected — migration not applied; apply would refuse until 0005 runs) |

Would-create term counts: **13 genres**, **89 themes** (91 raw seed themes minus the two alias merges: `Magic school`→`Magic academy`, `Quests`→`Quest`), **8 tags** (`platform-royal-road`, `power-cultivation`, `power-litrpg`, `power-system`, `power-time-loop`, `protagonist-ensemble`, `protagonist-female`, `protagonist-male`). Details rows that would be created: 46 (one per inserted book). Records skipped: the 4 partials only. Post-dry-run snapshot re-verified unchanged: 3 books, 5 genres, 0 themes, 0 tags.

Data-loss / mapping concerns carried into import, unchanged from L2.1: fields intentionally stored only in `book_details` (canonical/metadata URLs, protagonist fields, power system, status, language, platform, alternative titles, provenance) — no longer dropped once 0005 is applied; `tone/pacing/length_category` remain null (no seed data; nothing invented); seed-original theme names are canonicalized in storage (originals preserved in the seed file).

## 8. Remaining risks

- **Migration not yet executed anywhere real:** 0005 is validated on SQLite (tests) and by inspection against project conventions, but MySQL-specific behavior (JSON column creation, CHECK enforcement, unique-index NULL semantics) follows platform-standard behavior that should be confirmed at execution time with the verification queries in §9. Downgrade drops `book_details` — after a real import that means provenance data loss (books/terms remain); treat downgrade post-import as destructive.
- **All-or-nothing apply:** one unexpected mid-batch failure aborts the whole import (by design); rerun-safe, but an operator must not interpret a partial console summary as partial success — the CLI exits non-zero and prints `{"aborted": ...}`.
- **Pre-existing duplicate:** the catalog’s two Sky Pride rows (royalroad + manual) are untouched by this importer (different namespace); work-level dedupe at read time remains the mitigation, as before.
- **Tag/slug vocabulary growth:** 89 new themes + 13 genres + 8 tags join a currently tiny vocabulary (incl. the junk genre `Survival preferred genres` already in DB — left untouched, out of scope).
- **Confidence vocabulary is seed-shaped** (`high/medium/low`); if future seed batches introduce other values, plan-stage validation will error those records loudly rather than coerce — intended.
- Single-process importer assumption (same class as existing ledgers); concurrent import processes against one DB would rely on the unique constraints + apply-time re-check, and are not a supported operating mode.

## 9. Exact execution commands — NOT EXECUTED

Run from the repository root, in order, only after explicit approval. **None of these were run in this segment** (only read-only equivalents: `alembic heads`, catalog snapshot SELECTs, and the CLI’s default dry-run).

```powershell
# 0. (optional) confirm current revision — read-only
.\.venv\Scripts\alembic.exe current

# 1. Apply the migration (creates book_details only; touches no existing data)
.\.venv\Scripts\alembic.exe upgrade head

# 2. Dry-run import preview (SELECT-only; expect inserted=46, excluded_partial=4,
#    details_table_exists=true, conflict=0, error=0)
.\.venv\Scripts\python.exe scripts/import_seed_catalog.py

# 3. Execute the import (single transaction; idempotent; safe to re-run)
.\.venv\Scripts\python.exe scripts/import_seed_catalog.py --execute

# 4. Verify idempotency: re-run dry-run (expect inserted=0, already_present=46)
.\.venv\Scripts\python.exe scripts/import_seed_catalog.py

# Rollback path if ever needed (drops book_details ONLY; destroys provenance
# details rows if import already ran — books/terms are unaffected):
#   .\.venv\Scripts\alembic.exe downgrade 0004_google_auth
```

**STOP. Migration not executed; nothing imported. Awaiting explicit approval.**

## 10. Addendum — 2026-12-11 execution (user instructed: finish the previous task)

The §9 commands were executed in order against the real MySQL database:

1. `alembic current` → `0004_google_auth`; pre-migration dry-run reconfirmed inserted=46, conflict=0, error=0, excluded_partial=4, `details_table_exists=false`.
2. `alembic upgrade head` → success (exit 0); `alembic current` → `0005_book_details (head)`. Migration validated on real MySQL.
3. Post-migration dry-run → inserted=46, excluded_partial=4, `details_table_exists=true`, conflict=0, error=0.
4. `import_seed_catalog.py --execute` → inserted=46, already_present=0, conflict=0, error=0, excluded_partial=4 (exit 0).
5. Idempotency dry-run → inserted=0, already_present=46, conflict=0, error=0. Rerun-safe confirmed on the real database.

Catalog after import (read-only snapshot): books=49 (3 pre-existing rows ids 1/7/8 untouched + 46 `open_library` rows ids 9–54), genres=18 (5 pre-existing + 13 new), themes=89, tags=8 (reserved-prefix encoding as designed). The 4 `partially_verified` seed records (A Deadly Education, Mother of Learning, Shadow Slave Book 1, The Three-Body Problem) remain excluded.

Targeted tests re-run after execution: `39 passed` (`tests/test_l2_seed_import.py`, `tests/test_l2_quality_gate.py`, `tests/test_migrations.py`).

**Status: EXECUTED. Migration `0005_book_details` applied; 46 verified seed records imported idempotently. No `.env` access, no live/metered calls, `LIVE_RESEARCH_ENABLED` unchanged, no commit/push.**
