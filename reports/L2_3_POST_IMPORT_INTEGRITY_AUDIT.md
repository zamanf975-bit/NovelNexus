# Phase L2.3 — Post-Import Integrity and Retrieval Audit

Date: 2026-12-11
Mode: **AUDIT-ONLY, read-only.** No database writes, no migration/downgrade, no import, no
scoring changes, no `.env` access, no live/metered calls, no commit/push. All MySQL checks
were SELECT-only inside a transaction that was rolled back. Audit scripts (temporary, outside
the repo): `l23_integrity.py`, `l23_seedcheck.py`, `l23_chroma.py`, `l23_smoke.py` under
`C:\Users\USER\AppData\Local\Temp\kilo\`.

**Headline: database integrity PASS (10/10 checks). Schema PASS. Regressions: none
(502 passed). Chroma index is stale by design (3 of 49 books indexed; importer does not
index, indexing happens lazily on the agentic search path). Retrieval smoke shows the new
genres/themes work, but protagonist/power metadata encoded in tags/`book_details` is not
consumed by deterministic structured matching.**

## Part 1 — Database Integrity (all read-only SELECTs)

| # | Check | Result |
|---|---|---|
| 1 | Total books / source distribution | **49** = `open_library` 46, `manual` 2, `royalroad` 1 |
| 2 | Imported Open Library records | **46** exactly; 0 with NULL `external_id` |
| 3 | `book_details` rows | **46** exactly |
| 4 | Orphan `book_details` (no parent book) | **0** |
| 5 | Imported books missing details row | **0** |
| 6 | Duplicate `seed_work_id` | **none** (unique index holds; 0 NULLs) |
| 7 | Duplicate `(source, external_id)` | **none** |
| 8 | Provenance validity | All 46 rows: `verification_status='verified'` (46/46), `confidence` high 37 / medium 9, `verified_at`=2026-12-10 (46/46), `canonical_url`/`metadata_url` present (46/46), 0 NULLs in any provenance column. Unknowns preserved verbatim as `'unknown'` strings (e.g. `power_system='unknown'` ×21), not NULLs and not invented values |
| 9 | Partials excluded | `A Deadly Education`, `Mother of Learning`, `Shadow Slave`, `Three-Body Problem`: **0 present** |
| 10 | Original three records unchanged | ids 1/7/8 identical to pre-import baseline (`SKY PRIDE` royalroad/107917, `Sky Pride` manual, `Cradle` manual); still 0 details rows, 0 genres/themes/tags each |

Additional import-quality checks:

- All 46 imported books have ≥1 genre and ≥1 theme; 0 missing cover URLs; 0 missing/empty descriptions.
- `alternative_titles` populated exactly where the seed had them (3 books): Harry Potter ("Harry Potter and the Sorcerer's Stone"), Mistborn ("Mistborn: The Final Empire"), The Name of the Wind ("The Kingkiller Chronicle: Day One").
- Persisted metadata distributions match the seed exactly: `protagonist_gender` male 27 / ensemble 9 / unknown 6 / female 4; `platform` Royal Road 2 / unknown 44; `publication_status` ongoing 1 / unknown 45; `original_language` English 1 / unknown 45.
- Tag encoding persisted exactly as designed — only the 8 reserved-prefix tags exist, attached only to imported books, 0 unexpected tags: `protagonist-male` ×27, `protagonist-female` ×4, `protagonist-ensemble` ×9, `power-cultivation` ×1, `power-litrpg` ×3, `power-system` ×2, `power-time-loop` ×1, `platform-royal-road` ×2.

### Approved genre overrides — verified in DB

- **Iron Prince (id 21): genres = [`Science Fiction`] only.** No `Progression Fantasy`. Tags: `protagonist-male`. Details: `power_system="CAD (Combat Assistance Device) with infinite growth potential"`.
- **The Perfect Run (id 45): genres = [`Urban Fantasy`] only.** Tags: `power-time-loop`, `protagonist-male`. Details: `power_system="Time save-point: redo life on death (per synopsis)"`.

### Clarification (not a defect): `seed_work_id` ≠ `external_id`

`seed_work_id` stores the **seed slug** (e.g. `a-court-of-thorns-and-roses`), while
`books.external_id` stores the Open Library work-key segment (e.g. `OL17352669W`); the OL key
also appears inside `canonical_url` (`https://openlibrary.org/works/OL17352669W`). The two
columns are in different namespaces by design; rows join via the `book_id` PK. Both are
unique/non-null across all 46 rows.

## Part 2 — MySQL Schema Verification (INFORMATION_SCHEMA, read-only)

- `alembic_version` = **`0005_book_details`** (head).
- Columns match the model exactly: `book_id int NOT NULL (PRI)`; `canonical_url varchar(500)`,
  `metadata_url varchar(500)`, `protagonist_gender varchar(20)`, `publication_status varchar(30)`,
  `original_language varchar(60)`, `platform varchar(60)`, `seed_work_id varchar(100)`,
  `verification_status varchar(30)`, `confidence varchar(20)` — all nullable;
  `protagonist_characteristics text`, `power_system text` — nullable; `alternative_titles json`;
  `verified_at date`.
- PK: `PRIMARY(book_id)`. Unique index: `ix_book_details_seed_work_id(seed_work_id)` (NON_UNIQUE=0). No secondary indexes (by design).
- FK `book_details_ibfk_1`: `book_id → books.id`, **DELETE_RULE=CASCADE**, UPDATE_RULE=NO ACTION. Session `@@FOREIGN_KEY_CHECKS=1`.
- CHECK constraint `ck_book_details_confidence`: ``confidence IS NULL OR confidence IN ('high','medium','low')``.
- No destructive cascade test was run against the real DB (per instructions); cascade behavior was previously proven on throwaway SQLite in L2.2 tests (`test_fk_cascade_on_orm_delete`, `test_fk_cascade_on_raw_sql_delete`).

**Schema verdict: PASS — real MySQL schema matches the L2.2 design.**

## Part 3 — Full Regression Suite

```
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=C:\Users\USER\AppData\Local\Temp\kilo\pytest-bt-l23
→ 502 passed in 181.91s (0 failed, 0 skipped reported)
git diff --check → exit 0 (CRLF-normalization warnings only, no whitespace errors)
```

Identical count to the pre-audit baseline (502). **No new regressions.** No tests or
production code were modified during this audit.

## Part 4 — Retrieval / Vector Index Audit (Chroma, read-only inspection)

Implementation facts (code-read):

- `ChromaBookIndex.sync_books` upserts by `str(book.id)` with a SHA-256 document-hash so unchanged books are not re-embedded; stale IDs are deleted. Documents are built by `build_book_document` from **title, author, description, genres, themes, tags, tone, pacing, length_category only — `book_details` fields are NOT included**.
- Indexing is **not** triggered by the seed importer. `sync_books` is called lazily inside the agentic path (`agentic_discovery_service.py:1431`, before `search`). The non-agentic semantic path (`semantic_recommendation_service.py:280`, `rank_books` with `similarity_by_book_id=None`) embeds documents locally per request and does not use Chroma at all.

Actual index contents (`novelnexus_books` collection):

- **Vector count: 3** — IDs `1`, `7`, `8` (the pre-import catalog). **None of the 46 imported books (ids 9–54) are indexed.**
- Metadatas are correct for those rows (`book_id`, `source`, `document_hash`); sources present: `royalroad`, `manual`.
- **Duplicate work vectors exist:** ids 1 and 7 are both *Sky Pride* (the pre-existing cross-source duplicate) — 3 vectors covering **2 unique works**, with two different description documents for the same work.
- Original Sky Pride/Cradle records are intact: stored documents match current DB title/author/description prefixes; no `Tags:`/`Themes:` lines (their DB rows have no tags/themes).
- **Metadata accessibility:** if a sync ran today, genres/themes/tags (hence the `protagonist-*` / `power-*` tag encoding) would enter documents via the `Genres:`/`Themes:`/`Tags:` lines. `book_details` fields (`protagonist_gender`, `power_system`, `alternative_titles`, URLs, verification fields) would **not** be embedded — they are invisible to both Chroma and the local-embedding path. Deterministic `score_book` structured matching reads genres/themes/tone/pacing/length only; tags participate solely in hard-avoid searchable text.

**Disclosure:** merely opening `chromadb.PersistentClient` for this read-only audit updated
`chroma_data\chroma.sqlite3` at the file level (SHA-256 changed
`7291F11E…→8F924AEA…`, mtime updated). No upsert/delete/query was issued and the **logical
collection contents are unchanged** (same 3 IDs/documents before and after); treat the file
hash change as a client-open side effect, not a content change.

**Recommendation (needs separate approval — not done here):** exercise the existing lazy
sync once (e.g. one agentic discovery request, which calls `sync_books` over all 49 books),
or run an approved one-off `sync_books(all_books)` script. No rebuild/recreate is required —
hash-based upsert handles the 46 new rows incrementally. Expect 49 vectors afterward
(3 existing hashes unchanged if DB text unchanged), including the duplicate Sky Pride pair.

## Part 5 — Recommendation Smoke Tests (offline, production `score_book` over real catalog)

Method: loaded all 49 books SELECT-only; scored with `score_book` + production
`rank_sort_key` + `dedupe_ranked_items`; synthetic preferences per query shape. No embeddings,
no Chroma queries, no live calls. **Retrieval visibility only — this does not validate
recommendation quality.**

| Query | Returned | Top results (score, evidence source) | Hard-constraint violations | Missing-metadata notes |
|---|---|---|---|---|
| Q1 `preferred_themes=["male protagonist"]` | **0** | — | 0 | 27 books carry `protagonist-male` tag and `book_details.protagonist_gender='male'`, but deterministic structured theme matching reads themes only; description fallback phrase absent → **invisible to scorer** |
| Q2 themes Academy + Magic academy | 4 | The Will of the Many 50.0, The Novice 50.0 (Academy); The Atlas Six 50.0, Harry Potter 50.0 (Magic academy) — all theme-metadata matches | 0 | Works as designed (1-of-2 theme match ⇒ 50.0 after normalization) |
| Q3 theme Time loops | 1 | The Perfect Run 100.0 (theme metadata) | 0 | Correct; also carries `power-time-loop` tag (unused by scorer) |
| Q4 genre Fantasy + avoid cultivation | 35 | Uprooted, Theft of Swords, The Will of the Many, The Way of Kings, The Warded Man (all 100.0 Fantasy genre) | **0** — 4 books hard-excluded: SKY PRIDE, Sky Pride, Cradle, Defiance of the Fall | Hard-avoid works across manual + imported rows |
| Q5 genre Progression Fantasy | 1 | Cradle 100.0 via **title/description fallback** | 0 | **No catalog book has the Progression Fantasy genre** (by seed design; Iron Prince intentionally SF-only) — preference is effectively unsupported except description text |
| Q6 genre Mystery + themes [male protagonist, Murder investigation] | 5 | #1 Storm Front 71.43 (Mystery genre + Murder investigation theme, both structured); others 42.86/28.57 via description fallback | 0 | Protagonist and power-system components contributed **nothing** (tags/details unread by scorer); result rests on genre+theme only |

Catalog-level metadata gap confirmed across queries: all 46 imported books have empty
`tone` (verified 46/46), and per the importer mapping also empty `pacing`/`length_category`;
those three preference categories are inert for imported books until populated.

## Discrepancies and remaining risks

1. **Chroma stale (expected, actionable):** 3/49 books indexed. Semantic *agentic* retrieval cannot see the 46 new books until a sync runs; non-agentic semantic path is unaffected (embeds locally per request). Fix requires approval (Part 4 recommendation).
2. **Protagonist/power metadata unreachable by deterministic scoring:** `protagonist-*`/`power-*` tags and all `book_details` descriptor fields exist in MySQL but no production matcher consumes them (Q1 returns 0; Q6 protagonist/power terms inert). Needs a design decision (tag-aware structured matching, or query-parser mapping to tag names) — not changed in this audit.
3. **Progression Fantasy genre absent by design:** Q5-style preferences hit only description fallback (Cradle). If product intent is PF as a first-class genre, seed/import policy must change — decision needed, not assumed.
4. **Empty tone/pacing/length on all imported books:** those preference categories silently contribute nothing for 46/49 of the catalog.
5. **Pre-existing duplicate Sky Pride rows** (ids 1/7) remain in both MySQL and Chroma; read-time work-dedupe mitigates ranking, but two vectors/documents persist until catalog cleanup is approved.
6. **`seed_work_id` semantics** are seed slugs, not OL keys (documented above) — future importers/reporting must not join on equality with `external_id`.
7. **Chroma file touched by client open** during this audit (logical contents unchanged) — noted for provenance; avoid assuming zero file-level side effects from `PersistentClient` opens.

## Compliance

- No DB writes/migrations/imports; no Chroma upsert/delete/rebuild (read-only `get`/`count` only; file-level touch disclosed in Part 4).
- No `.env` opened or modified; no live/metered API calls; no embeddings computed; no code/test changes; no commit/push; all pre-existing uncommitted work preserved.
- **STOP. Awaiting approval before any reindex, tagging-policy change, or scorer change.**
