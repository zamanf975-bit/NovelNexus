# Phase L2.6 — Genre/Tag Policy Review and Implementation Report

Date: 2026-12-11
Status: **PASS WITH LIMITATIONS** (policy implemented at match level; **no database
writes** — catalog-record changes that need human review are proposals below. Gate:
full suite 537 passed.)

## Audit basis (read-only, all 49 books)

Temporary audit scripts: `l23_integrity.py` (L2.3), `l26_audit.py`, `l26_counts.py`
under `C:\Users\USER\AppData\Local\Temp\kilo\`. Note: an initial count query had a
`LEFT JOIN COUNT(*)` bug (zero-book genres also showed 1); corrected counts below use
`COUNT(book_id)`.

### Genres (18 rows, 14 attached to books)

Attached: Fantasy 36, Science Fiction 9, Epic Fantasy 6, Epic 5, LitRPG 3,
High Fantasy 2, Urban Fantasy 2, and seven singletons (Action & Adventure, Adventure,
Hard Science Fiction, Historical, Mystery, Romance, Science Fantasy).
**Zero-book legacy rows:** `cultivation`, `Progression`, `Progression Fantasy`,
`Survival preferred genres`.

### Themes (89 kinds, every one attached to ≥1 book; 71 singletons, 18 multi-book)

Long tail is expected for seed-derived vocabulary (min 1 / max 5 books per theme).
Near-duplicate *looking* pairs audited and **kept distinct** (no evidence of equivalence):
`Quest`/`Rescue quest`, `Magic`/`Magic academy`/`Magic and monsters`/`Dark magic`,
`Politics`/`Political hierarchy`/`Political intrigue`, `Secret order`/`Secret societies`,
`Survival`/`Survival of humanity`, `Academy`/`Magic academy`/`Military academy`.
Generic singular/plural normalization in `theme_aliases` already covers
`Wizards/Wizard`-type variants. **No new theme aliases were added** — none beyond
`magic school→magic academy` and `quests→quest` (L2.1) is evidence-confirmed.

### Tags / dimensions

Reserved tags (8) are the only tags in the catalog and attach only to imported books.
Dimensions audited as distinct and kept distinct: genre (what it is), theme (narrative
material), power tag + `book_details.power_system` (mechanic), platform, protagonist,
publication status. The three manual records (ids 1, 7, 8) have no
genres/themes/tags/details at all — a catalog limitation, not a policy violation.

### Granularity findings (reported, not merged)

- `Epic` (5 books) vs `Epic Fantasy` (6) vs `Fantasy` (36): overlapping umbrella labels
  from seed evidence; books carry combinations (e.g. `Epic Fantasy + Fantasy`). Merging
  would invent equivalence — retained as-is; ranking already weights specific themes
  above broad genres.
- `High Fantasy` attached to only 2 of many plausible fantasy books (inconsistent
  granularity in seed labels) — retained; flagged for future seed-policy tightening.
- Fantasy covers 36/49 books, so a Fantasy genre preference alone is weakly
  discriminating (ties resolved by evidence breadth; see L2.7 indeterminate rate).

## Progression Fantasy — decision

**PF is a first-class genre** (the genre row exists; user profiles/queries already use
the term). Assignment policy going forward: assign the PF genre only on explicit
evidence — seed genre explicitly PF, or synopsis/power text explicitly describing
progression-fantasy mechanics. It is **not** auto-assigned from vague labels.

Current catalog state: no book carries the PF genre. The one verified
cultivation-progression record is *Defiance of the Fall* (Cultivation theme +
`power-cultivation`/`power-litrpg`/`power-system` tags + verified power-system text;
genres Fantasy/LitRPG).

**Match-time implementation** (`backend/services/recommendation_scoring.py`, no DB
assignment): a `Progression Fantasy` genre preference structured-matches when the book
has (a) exact PF genre → evidence `book genre metadata`; else (b) the legacy
`Progression` genre, or (c) **both** verified signals — Cultivation theme **and**
`power-cultivation` tag — → evidence `book genre-equivalence metadata (verified
progression evidence)`. Either signal alone never suffices. This keeps tags from
*silently* becoming genres: the equivalence is explicit, conjunctive, evidence-labeled,
and unit-tested; no genre row is ever written by matching.

- **Iron Prince**: untouched (`Science Fiction` only; no cultivation theme/tag) and
  explicitly tested non-matching for PF.
- **The Perfect Run**: untouched (`Urban Fantasy` only).
- **Cradle / Sky Pride (manual)**: represented by description text only. PF preference
  reaches Cradle via the pre-existing title/description fallback; cultivation exclusion
  binds via description (`cultivating power`) exactly as before. Enriching these manual
  records with genres/themes/tags is a **proposal needing human approval** (no invented
  metadata), not done here.

## Policy (final)

1. **Genres** = seed/user-asserted shelving categories. Match = exact genre, plus the
   single documented PF equivalence above. Genre preference never matches from tags alone.
2. **Themes** = narrative material; matched alias-aware via `theme_aliases`
   (confirmed equivalents only; unrelated concepts never merge).
3. **Power/platform/protagonist/status** = verified `book_details` fields first,
   reserved-prefix tags as compatible signals (L2.5); boolean per preference (no double
   counting); `unknown` = missing evidence.
4. **Tags never silently become genres**; the PF equivalence is the sole, explicit,
   conjunctive exception at match level and creates no assignments.
5. **Unknown stays unknown** — no inference from author/title/cover/genre.
6. Approved mappings are frozen: Iron Prince = Science Fiction only;
   The Perfect Run = Urban Fantasy only; no PF added to either.

## Proposals requiring human review (NOT applied; no DB writes in this phase)

1. Delete or repurpose the 4 zero-book genre rows (`cultivation`, `Survival preferred
   genres` are junk/preference artifacts; `Progression`/`Progression Fantasy` now have
   match-time meaning — keep PF row, consider retiring `Progression`).
2. Human-approved metadata enrichment for manual records ids 1/7/8 (genres/themes/tags),
   and resolution of the duplicate Sky Pride pair.
3. Future seed policy: require explicit PF/cultivation evidence before assigning the PF
   genre; tighten `High Fantasy` assignment criteria.
4. Consider assigning PF genre to Defiance of the Fall at import-policy level (would
   require an approved DB write; match-time equivalence already covers retrieval).

## Validation

- New `tests/test_l2_genre_tag_policy.py` (13 tests): PF exact/legacy/conjunctive
  matches; single-signal non-matches; Iron Prince non-inference; cultivation exclusion
  unaffected; genre↔tag dimension distinction both directions; alias boundaries
  (Dark magic, Rescue quest, bare Magic); approved mappings unchanged.
- Targeted set incl. L2.5/L2.1/import tests: **72 passed**.
- **Full suite: 537 passed** (524 + 13 new), 0 failed.
- Zero-book genre rows identified with corrected counts (audit-script bug found and
  fixed during the phase; production data unaffected).
