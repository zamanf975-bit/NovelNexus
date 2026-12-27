# NovelNexus — Phase 2B-1 Implementation Report

Date: 2026-12-10 · Scope: the three authorized correctness fixes only.
No schema/migration/`.env`/dependency changes, no catalog imports, no live
API calls, no commits. Benchmark/baseline files untouched.

**Test results: full suite 434 passed, 0 failed** (406 baseline + 28 new);
`git diff --check` clean (exit 0). Focused cross-mode run (Phase 1 + quality +
recommendations + semantic + agentic-external + Tavily): 104 passed.

---

## Fix 1 — Morphology-aware cultivation matching

**Root cause.** `_avoided_matches` matched avoid terms by exact normalized
token (plus singular/plural variants). Cradle's description says "cultivating power", which never equals the token `cultivation`, so a cultivation exclusion scored it 100.0 with no avoided match. Confirmed
at runtime in the Phase 2A baseline (violations on Q02/Q45/Q46, all Cradle
via the stem `cultivating`).

**Change** (`backend/services/recommendation_scoring.py`):
`_AVOID_ALIASES["cultivation"]` is now a guarded, explicit family —
`cultivation, cultivate, cultivates, cultivating, cultivated, cultivator,
cultivators, xianxia, wuxia` — matched as whole tokens only (no substring,
no generic stemmer). A symmetric reverse map (`_ALIAS_FAMILY`) makes the
family apply whichever form the user wrote (avoid `xianxia` also catches
`cultivation` text and vice versa). The existing negation guard is unchanged
and still protects "no cultivation", "without cultivation", and
"cultivation-free" (token following the match is `free`).

Because `_avoided_matches` is the single matcher behind `score_book`
(local + deterministic) and `score_external_candidate` (external), the same
behavior now applies to saved-profile exclusions, current-query exclusions,
local, external, and fallback candidates — no per-path copies.

**Known accepted tradeoff:** the token `cultivated` in the benign sense
("a cultivated gentleman") will match. The spec explicitly lists `cultivated`
as a form to detect; exact-token matching keeps ordinary lookalikes
(`culture`, `agriculture`, `cult`) safe — regression-tested.

## Fix 2 — Work-level deduplication

**Root cause.** No identity grouping existed: *SKY PRIDE* (id=1) and
*Sky Pride* (id=7) are the same work in two editions and routinely occupied
two adjacent slots (11/20 semantic lists in the baseline).

**New module `backend/services/work_dedupe.py`:**
- Identity: normalized title (casefolded word tokens, leading article
  stripped) + author agreement. Same work iff titles are identical **and**
  authors do not conflict: both present → must be equal; exactly one missing
  → may merge (local↔external case); **both missing → never merge**;
  conflicting authors → never merge. Similar-but-not-identical titles never
  merge.
- Representative: deterministic — most complete record first
  (description ≥80 chars, description length, metadata count, external
  reference), then higher score, then lowest stable id. Records are read,
  never modified/deleted.
- `dedupe_ranked_items()` for result dicts (`book` or `external_book` shapes),
  `dedupe_similarities()` for retrieval id→similarity maps.

**Wiring (all before top-N selection):**
- `rank_books` (semantic/Discover): dedupe after sort, before `[:limit]`.
- `get_recommendations` (deterministic): same.
- `search_with_agents`: Chroma `initial_retrieval` deduped by work before
  Crew 1; combined local+external `ranked_all` deduped before Crew-2 limits,
  with Crew-2 evaluation inputs filtered to representative ids, so a local
  edition and its external twin cannot both consume slots.

## Fix 3 — Query-aware deterministic fallback

**Root causes (two, both confirmed).**
1. Deterministic scoring used only saved-profile preferences; with an empty
   profile every positive component was 0 → `[]` on 20/20 baseline prompts.
2. Deeper: password registration never creates a `UserProfile` row, and
   `get_recommendation_context` returned `([], {}, [])` when the profile was
   missing — discarding the whole catalog before scoring even began.

**Changes:**
- `recommendation_service.get_recommendation_context`: missing profile now
  yields empty preferences but the full non-library catalog (saved-profile
  preferences preserved when a profile exists).
- `query_preferences.extract_query_positive_preferences()` (new): fixed,
  whole-phrase lexicon extracting genre (`fantasy`, `litrpg`, `urban fantasy`,
  …) and theme (`progression`, `found family`, `ability theft`, `academy`,
  …) preferences actually stated in the query. No metadata is invented for
  books; scoring still requires the candidate's own genres/themes/text to
  contain the term.
- `get_recommendations(..., query_soft_preferences=...)` merges those over
  the saved profile (deduplicated, case-insensitive); hard exclusions
  (`extra_content_to_avoid`, Phase 1) still apply first and are not weakened.
- `search_recommendations` computes query soft preferences once and passes
  them to **both** deterministic branches (semantic-disabled and
  semantic-failure), which is also where agentic failures land — one shared
  path, no drift. Empty results now carry an explicit
  "No eligible recommendations match your query and saved preferences."
  suffix instead of silently padding or returning unsupported candidates.
  Evidence thresholds unchanged (`score > 0` via real matches only).

## Tests added (`tests/test_recommendation_phase2b1.py`, 28 tests)

- **Fix 1 (16 incl. parametrized):** Cradle description rejected for
  `cultivation`; each listed word form rejected; `cultivation-free`,
  `no/without/not cultivation` descriptions retained; no-evidence book
  eligible; `agriculture/culture/cult` false-positive regression; symmetric
  `xianxia` family.
- **Fix 2 (7):** duplicate editions collapse in `rank_books` with the
  most-complete edition representative (id=7 over id=1); conflicting authors
  and both-authors-missing are **not** merged; similar titles not merged;
  local+external same work → one slot (via the exact `dedupe_ranked_items`
  used by the agentic pool); deterministic client path dedupes real
  duplicate rows inserted in the test DB.
- **Fix 3 (7, all through `POST /recommendations/search`):** empty profile +
  useful query returns the eligible book; empty profile + exclusions
  (Cradle rejected, eligible kept); all-excluded → `[]` with reason;
  insufficient-evidence book absent; pool smaller than limit returns fewer;
  agentic-failure and semantic-failure fallbacks both become query-aware
  (previously empty). Existing Phase 1 / semantic / agentic / Tavily suites
  re-run green (104 focused, 434 full).

## Before / after (real 3-book catalog, read-only verification)

| Query (deterministic mode, empty-pref user) | Before (2A baseline) | After (this phase) |
|---|---|---|
| Q01 progression fantasy, male protagonist | `[]` (0/20 empty) | `[Cradle 100.0]` — query-derived genre/theme match on real description text |
| Q45 flagship exclude cultivation/harem | deterministic `[]` (wrong reason); semantic `[Cradle]` sole result (wrong book) | `[]` with explicit "No eligible…" message — Cradle rejected by morphology fix, id=1 by explicit token, id=7 has no matching evidence; fewer/zero is correct here |
| Duplicate Sky Pride editions | both slots in 11/20 semantic lists | one representative slot (unit/integration tested; catalog unchanged) |

Semantic mode keeps its behavior except dedupe now collapses the two Sky
Pride editions to the most complete one before top-N.

## Cross-workflow validation

- **Your Recommendations (agentic):** query exclusions extracted pre-retrieval
  (Phase 1) now also match cultivation word-forms; combined-pool dedupe and
  Chroma-retrieval dedupe wired; Crew-2 exact-once validation unchanged.
  (Agentic runtime still requires a live LLM — not exercised live here;
  covered by mocked integration tests as before.)
- **Discover (semantic):** exclusions + dedupe in `rank_books`; duplicate
  slots eliminated.
- **Deterministic + both failure fallbacks:** query exclusions (Phase 1),
  query soft preferences (Fix 3), dedupe (Fix 2), empty-profile catalog access
  (Fix 3 root cause 2). Saved-profile preferences preserved and merged under
  query preferences.
- Traces: Q45 (above), no-profile query (Fix 3 tests: missing profile row →
  catalog considered, query prefs score, exclusions enforced), all-violate
  query (`test_deterministic_all_excluded_returns_empty_with_reason`).

## Remaining risks / limitations

- `cultivated` benign-sense false positives accepted per spec (exact token).
- Stemming beyond the cultivation family is intentionally **not** generic;
  other morphology pairs (e.g. avoid `romance` vs text `romantic`) still
  rely on exact tokens + alias list. `romantic` is a plausible next gap.
- Dedupe identity is title+author only: same-work records with conflicting
  author spellings ("J. K. Rowling" vs "J.K. Rowling" — normalized tokens
  actually handle this) or translated titles will not merge; both-authors-
  missing records never merge by design.
- Query soft-preference lexicon is fixed (~22 genres / ~22 themes);
  niche stated preferences outside it are ignored by the fallback (semantic
  and agentic paths unaffected).
- The 3-record catalog still cannot validate recommendation *quality*;
  these fixes remove confirmed correctness defects only. Precision@5/nDCG@5
  remain NOT MEASURABLE until catalog expansion + labeling (Phase 2B-2+).

*Files changed this phase: `backend/services/recommendation_scoring.py`,
`backend/services/work_dedupe.py` (new), `backend/services/query_preferences.py`,
`backend/services/recommendation_service.py`,
`backend/services/semantic_recommendation_service.py`,
`backend/services/agentic_discovery_service.py`,
`tests/test_recommendation_phase2b1.py` (new), this report.
Awaiting approval for the next phase.*
