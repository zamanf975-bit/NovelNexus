# Phase L2.5 — Metadata-Aware Matching Report

Date: 2026-12-11
Status: **PASS** (gate: full suite 524 passed; Chroma re-synced for new document format)

## Baseline problem (from L2.3 audit)

Deterministic `score_book` structured matching read only genres/themes/tone/pacing/length.
Verified protagonist/power/platform/status metadata in `book_details` and the
reserved-prefix tags were invisible: a "male protagonist" preference returned **0** books
despite 27 verified male-protagonist records, and combined queries silently ignored the
protagonist/power components.

## Implementation (files changed)

### `backend/services/recommendation_scoring.py`

- New `_metadata_match_source(preference, book)` resolving theme-category preferences
  against verified metadata, in authoritative-source order:
  1. **Protagonist gender/type** — phrases (`male/female/ensemble protagonist|lead|main character`,
     `ensemble cast`) vs `book_details.protagonist_gender`, then `protagonist-*` tag.
  2. **Platform** — `royal road` phrases vs `book_details.platform`, then `platform-royal-road` tag.
  3. **Publication status** — `ongoing/completed/complete/finished` vs `book_details.publication_status`.
  4. **Power system** — phrase match against `book_details.power_system` text, then
     `power-*` tag equivalence (`time loop(s)`, `litrpg`, `system`, `cultivation`).
  5. **Protagonist characteristics** — phrase match against verified
     `book_details.protagonist_characteristics` text.
- `book_details` is authoritative; tags are compatible signals. Matching is boolean per
  preference, so the same fact in tag + details is counted **exactly once**, and the
  evidence string names the source actually used (`book protagonist metadata (book_details)`,
  `book power-system tag metadata`, etc.). Theme matches still resolve first
  (`book theme metadata`), preserving prior evidence contracts.
- `_known_detail_value`: `"unknown"`/NULL/empty values are missing evidence — never a
  positive match, never an exclusion trigger, never inferred from author/title/genre/cover.
- Hard-avoid searchable text now also includes verified-details phrases gender
  (`male protagonist`, …), characteristics, power-system text, platform, status, and
  tag-derived phrases (`power-time-loop` → `time loop`, `protagonist-male` → `male protagonist`).
  Existing alias families, negation guards, and the check-avoid-first flow are unchanged,
  so contradictory soft+hard constraints resolve to the hard constraint (score 0).
- `_structured_match_source` generalizes the old boolean+fixed-label logic; category
  weights and normalization are untouched.

### `backend/services/semantic_recommendation_service.py` (`build_book_document`)

- Appends deterministic details lines for **known** values only, fixed order:
  `Protagonist:`, `Power system:`, `Platform:`, `Publication status:`.
  `"unknown"` values are omitted (never indexed as content); provenance/audit fields
  (URLs, seed ids, confidence, verified_at, alternative titles) are excluded as noise.
  Books without details produce byte-identical documents (hash-stable).

### `backend/services/query_preferences.py` (deterministic parser)

- `_THEME_PHRASES` extended: `male/female protagonist|lead|main character`,
  `ensemble cast/protagonist`, `time loop(s)`, `royal road`, `ongoing` — extracted into
  `preferred_themes` for the query-aware fallback. (Hard exclusions, incl.
  "male protagonist only" → avoid female, were already extracted deterministically.)

### `tests/test_l2_metadata_matching.py` (new, 22 tests)

Male/female/ensemble via details and via tag; tag+details double-count guard;
unknown/NULL never matches; no gender inference; characteristics phrase; time-loop via
details text and via tag; LitRPG/system/cultivation power matching; unknown power never
matches; platform via details/tag; status ongoing vs fabricated completed;
cultivation exclusion binds theme and power tag; contradictory avoid wins;
avoid "time loop" binds tag; negated metadata text does not trigger avoid; document
builder inclusion/omission/hash-stability; parser extraction.

## Validation

- Targeted set (new L2.5 tests + quality gate + recommendations + semantic + phase1/quality): **92 passed**.
- **Full suite: 524 passed** (502 baseline + 22 new), 0 failed.
- Chroma re-sync after document-format change (existing `sync_books`): 49 vectors;
  **42 documents re-embedded** (imported books gaining ≥1 known-value details line; 4
  imported books have all-unknown descriptor fields so their documents are unchanged;
  IDs 1/7/8 hashes unchanged); immediate re-run embedded **0** texts, hashes stable.

## Behavior before → after (spot checks)

- `preferred_themes=["male protagonist"]`: 0 → matches all 27 verified male records
  (details-authoritative evidence; tag-only books also match).
- Combined mystery + male protagonist + murder investigation: protagonist term now
  contributes; power-system preferences (e.g. `time loops`, `litrpg`) resolve via
  details/tag instead of being inert.
- Cultivation exclusion unchanged (still hard-excludes theme/tag/power-text matches,
  including imported Defiance of the Fall and manual Sky Pride/Cradle).

## Limitations

- Power-system matching is phrase/tag equivalence, not semantic inference — vague
  preferences ("magic system") match only if the verified text/tag actually contains them.
- Publication-status vocabulary is seed-shaped (`ongoing` present; `completed` matches
  nothing in current catalog because no record asserts it — correct, not fabricated).
- `protagonist_characteristics` is matched in the scorer but not embedded in Chroma
  documents (kept out to avoid noise); revisit only with evidence of benefit.
