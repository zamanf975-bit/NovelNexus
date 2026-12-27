# Phase L2.1 — Pre-Import Quality Gate Report

Date: 2026-12-10
Approved decisions applied: `source="open_library"`; `external_id` = final Open Library work-key segment; seed-verified tag encoding under a documented collision-safe convention; explicit theme alias map for confirmed equivalents only. **Actual database import NOT approved and NOT performed.** No migrations, no live/metered API calls, no `.env` access, `LIVE_RESEARCH_ENABLED` untouched (still default-off), no commit/push, pre-existing uncommitted work preserved.

**Status: quality gate implemented and measured offline. Ready for import decision; nothing imported.**

> Errata to the L2 report (§7, G2-13): the category weights were in fact **equal** (genres 0.35 / themes 0.35), so The Perfect Run tied generic Fantasy-only matches at 50.0 and lost the alphabetical tie-break in the v1 evaluator — it was tie-fill burial, not weight dominance. §3/§5 below correct and address the actual mechanism.

## 1. Proposed genre assignments (evidence-backed, not silently applied)

The two genre-less seed records, with the exact evidence relied on. Proposals live as the explicit `PROPOSED_GENRE_OVERRIDES` constant in `backend/services/seed_catalog_mapping.py` and are applied **only** when a caller passes them in (a regression test pins that the default mapping assigns nothing). The Gold-v2 v2 run (§5) applied them under that label.

**Iron Prince → `["Science Fiction"]`** (work_id `iron-prince`)
- Seed themes: `Military academy`, `Artificial intelligence`.
- Seed power system: "CAD (Combat Assistance Device) with infinite growth potential".
- Synopsis evidence: "the most powerful artificial intelligence in human history takes an interest in him"; "Granted a CAD—a Combat Assistance Device—with awful specs but an infinite potential for growth"; "one of the top military academies in the Collective"; combat-tournament circuits as mass entertainment.
- Reasoning: humanity-scale technological setting (AI, device, "human history", a polity called the Collective) — Science Fiction within the seed’s own genre vocabulary. Considered and held back: `Progression Fantasy` (exists as a DB genre from Sky Pride) — the growth/ranking-climb elements are real, but the synopsis frame is science-fictional, and importing a second genre on inference alone was judged overreach. If the approver prefers, `["Science Fiction", "Progression Fantasy"]` is a one-line change to the proposal constant.

**The Perfect Run → `["Urban Fantasy"]`** (work_id `the-perfect-run`)
- Seed themes: `Time loops`, `Superpowers`.
- Seed power system: "Time save-point: redo life on death (per synopsis)".
- Synopsis evidence: "Ryan 'Quicksave' Romano is an eccentric adventurer with a strange power: he can create a save-point in time and redo his life whenever he dies. Arriving in New Rome, the glitzy capital of sin of a rebuilding Europe, he finds the city torn between mega-corporations, sponsored heroes, superpowered criminals, and true monsters… potions can grant the power to rule the world".
- Reasoning: city-centric, near-contemporary frame (mega-corporations, sponsored heroes/criminals) with overt magic/supernatural elements (potions, monsters) — the seed vocabulary’s `Urban Fantasy` (cf. Storm Front) is the precise fit. Plain `Fantasy` was considered and rejected as less precise for the setting. Note the practical effect measured in §5: even with `Urban Fantasy`, the book still misses a literal `Fantasy` genre preference — its rescue comes from the theme-weight fix, exactly as intended.

Both proposals stay inside the existing seed genre vocabulary (asserted by test).

## 2. Tag encoding convention and theme alias map (approved decisions, implemented offline)

**Tag encoding** (`seed_catalog_mapping.encode_tags`) — reserved-prefix namespace, tag name == slug, emitted only from seed-verified values, never inferred:

| Prefix | Source field | Values |
|---|---|---|
| `protagonist-female` / `protagonist-male` / `protagonist-ensemble` | `protagonist_gender` | `unknown` → no tag |
| `platform-<slug>` | `platform` | `unknown` → no tag (e.g. `platform-royal-road`) |
| `power-cultivation`, `power-litrpg`, `power-system`, `power-time-loop` | `power_system` text | curated keyword triggers only (`cultivation`; `litrpg`; `system`; `time save-point`/`time loop`); `unknown`/unlisted mechanics → no tag; power descriptions are never copied into tags |

Collision safety: the three reserved prefixes cannot collide with free-form curated tags by construction, encoded slugs are unique per record, and `validate_tag_encoding` (called inside `encode_tags`) rejects any non-prefixed name — pinned by tests. Known boundary: an avoided-content preference for the literal phrase "female protagonist" will **not** match the encoded tag `protagonist-female` in the avoided-text search (different token sequence); the tag’s current scoring roles are structured-text presence for related terms, catalog browsing/filtering, and provenance. Promoting encoded protagonist/power tags into positive theme matching is a possible future scorer change, deliberately not folded into this gate.

**Theme alias map** (`backend/services/theme_aliases.py`, single source of truth, used by both the scorer and the import mapping):

- `magic school` → canonical `magic academy` (display `Magic academy`)
- `quests` → canonical `quest` (display `Quest`)

Plus narrow trailing-`s` singular/plural tolerance in *matching* only (mirrors the existing avoided-content matcher; no stemming). Explicit non-merges pinned by tests: `Dark magic` ≁ `Magic academy`; `Rescue quest` ≁ `Quest`; `Magic` ≁ `Magic academy`. At import-mapping time, themes are stored under canonical display names (seed file remains the archival record of original names).

## 3. Scoring/ranking changes

1. **Theme alias normalization in the production scorer** (`recommendation_scoring._structured_match`, themes branch now delegates to `theme_aliases.themes_match`). Applies to all books, not just seed imports.
2. **Category weight rebalance** (`CATEGORY_WEIGHTS`): genres 0.35 → **0.30**, preferred_themes 0.35 → **0.40** (tones/pacing/length stay 0.10; sum stays 1.0). Rationale: themes are narrower intent signals than broad genres; a perfect theme-only match (57.14 under a genres+themes preference set) now outranks a generic genre-only match (42.86) instead of tying at 50.0 and falling to tie-break order. One existing exact-score assertion was updated with its arithmetic shown in the test (78.12 → 81.25; §4).
3. **Tie-break with evidence breadth** (`rank_sort_key` in `recommendation_service`, now shared by `semantic_recommendation_service`): sort by `(score, #matching_preferences, #matching_genres, book_id)` descending — replacing `(score, book_id)`. Where matched-evidence breadth differs, richer evidence now wins ties instead of id order. Where score *and* evidence are identical, no discriminating signal exists: the final id tie-break is retained for determinism (production must return a stable list), and relevance beyond that is **not manufactured** — the Gold-v2 v2 evaluator flags such prompts `indeterminate_tie_at_cutoff` when the rank-5/rank-6 boundary falls inside an identical-evidence tie group, and reports metrics with and without them (§5). The L1 orchestrator and CrewAI ranking sorts (score-only, flag-gated/off-default paths) were left untouched.

## 4. Tests

New `tests/test_l2_quality_gate.py` — **16 tests, all passing**: alias matching both directions (Magic school/academy, Quest/Quests), non-merge guards, singular/plural variants, weight sum + theme>genre dominance with exact 57.14/42.86 values, `rank_sort_key` breadth behavior, tag encoding (verified-fields-only, unknowns emit nothing, non-reserved names rejected), theme canonicalization+dedupe, core mapping (source/external_id/provenance), genre overrides applied only when explicitly passed, proposals confined to seed vocabulary.

Full suite: **481 passed** (465 baseline + 16 new), 0 failed. One pre-existing assertion updated: `tests/test_recommendations.py` exact score 78.12 → 81.25, verified arithmetically under the new weights ((0.30·½ + 0.40·1 + 0.10·1)/0.80 = 0.8125) with the derivation recorded in the test.

## 5. Gold-v2 before/after (14 prompts, offline, simulated 46-book corpus)

V2 corpus = `seed_catalog_mapping` output with `PROPOSED_GENRE_OVERRIDES` applied and tags encoded; ranking mirrors production `rank_sort_key` (synthetic transient ids in seed order). V1 (L2) used title-asc tie-break and the old weights/corpus — per-prompt deltas below are therefore the combined effect of §§1–3, which is the gate being measured.

| Metric (14 prompts) | Before (L2) | After (L2.1) |
|---|---|---|
| Precision@5 strict | 0.286 | **0.314** |
| Precision@5 inclusive | 0.514 | 0.486 |
| Expected recall (macro) | 0.75 | **0.857** |
| Expected hits (of 26) | 20 | **22** |
| Constraint violation rate | 0.0 | **0.0** |
| Duplicate rate (raw top5) | 0.0 | **0.0** |
| Mean MRR | 0.55 | 0.55 |

Targeted goals achieved:
- **G2-04 Magic academy:** Harry Potter enters top5 (#4) via the alias; recall 0.5 → **1.0**, P@5 0.2 → 0.4. (MRR dips 1.0 → 0.25: The Will of the Many/The Novice match the `Academy` preference and win the identical-evidence tie on id order — acceptable-set members ahead of expected ones; still a recall fix.)
- **G2-13 Time loops:** The Perfect Run now ranks **#1** (MRR 0 → 1.0, recall 0 → 1.0) via the theme-weight tilt plus its proposed genre; no longer buried.

Unchanged where no signal exists: **G2-11/G2-12 (exclusion-only) remain P@5 = 0** and are flagged indeterminate — with a single broad `Fantasy` genre preference, most of the corpus ties at identical score+evidence, so top5 membership is tie-order, not relevance. The gate does not pretend otherwise; production’s semantic path (not measurable in this offline lexical harness) is the differentiator there. Overall 12/14 prompts flag indeterminate at the cutoff in this 46-book corpus — identical-evidence ties are endemic at this scale with 1–2 preference values per prompt; the honest reading is that headline P@5 carries ±tie-order noise, while recall (set membership) moved only via the two targeted fixes (+2 expected hits, both in G2-04/G2-13). Inclusive P@5’s small dip (−0.029) is the same tie churn swapping acceptable↔expected occupants (e.g. G2-14). Determinate-only aggregate (2 prompts) is reported in the evaluator output for completeness but is too small to headline.

Safety metrics held: **constraint violations 0 both runs** (G2-11 excluded Defiance of the Fall; G2-12 excluded ACOTAR/Fourth Wing/Uprooted), **duplicate rate 0 both runs**.

## 6. Metadata persistence design (design only — no migration implemented)

Fields needing a home (currently column-less): `canonical_url`, `metadata_url`, `protagonist_characteristics`, `protagonist_gender` (structured value beyond the encoded tag), `power_system`, `publication_status`, `original_language`, `platform`, `alternative_titles` (list), plus provenance: `seed_work_id`, `verification_status`, `confidence`, `verified_at`. `seed_catalog_mapping.map_seed_record` already returns all of these in its `provenance` sidecar, so import-time traceability (§7 of the mandate) is preserved regardless of option chosen; the sidecar is the input contract for whichever storage lands.

| Criterion | A. Additive columns on `books` | B. Separate 1:1 `book_details` table | C. Single JSON column `book_metadata` |
|---|---|---|---|
| Migration | One Alembic revision adding nullable columns | One revision, new table + FK | One revision, one column |
| Queryability | Best: indexable scalars (platform/status/language filters) | Good: indexed in details table; reads join | Poor: no constraints/indexes without functional-index gymnastics |
| Hot-path impact | Widens every book row fetch (list views) | None unless joined | Widens rows by blob size |
| Validation | DB types/lengths enforced | DB types/lengths enforced | App-side only; type drift risk |
| Flexibility | New field = new migration | New field = new migration | Free-form, no migration per field |
| Scorer access | Direct attributes | Needs join/opt-in load | Parse per use |

**Recommendation: Option B** (`book_details`: `book_id` PK/FK CASCADE, the scalar fields above with the lengths already used elsewhere — e.g. URL 500, status 30, language/platform 60 — `alternative_titles` as a MySQL `JSON` column inside details, plus provenance columns). Rationale: these fields are display/provenance data, read on detail views rather than in ranking hot paths; B keeps the `books` table and its queries untouched, allows the details lifecycle (optional, deletable) to evolve independently, and still gives typed, indexable columns where filtering is plausible. Option A is an acceptable simpler alternative if the approver prefers fewer tables; Option C is not recommended for fields that should stay queryable and validated. Either way: additive nullable schema, existing 3 books unaffected (no details rows — LEFT JOIN semantics), backfill = the seed sidecars. **No part of this design has been implemented; it requires separate approval and its own migration task.**

## 7. Remaining risks / open items

- **Tie-order arbitrariness at small scale** (§5): with 1–2 preference values, identical-evidence ties dominate; P@5 movements within tie groups are noise. Mitigation if desired later: richer preference extraction in production query parsing (already partially present) and semantic-path evaluation on the real imported catalog.
- **Weight tilt is a judgment call** (themes 0.40 > genres 0.30), validated only against Gold-v2 + existing suite. It changes scores for every catalog search; the one exact-score test was updated transparently. Production telemetry doesn’t exist yet to confirm the tilt helps real users — flagged, not hidden.
- **Alias map is intentionally tiny** (2 families). Other near-duplicates in the 91 seed themes (e.g. `Magic`/`Magic and monsters`, `Empire`/`Imperialism` — judged *not* equivalent and left unmerged) remain distinct; extending the map needs per-pair confirmation.
- **Tag encoding does not feed positive theme matching** (§2 boundary); protagonist/power preferences remain theme/description-driven until/unless a future scorer change promotes encoded tags.
- **Genre proposals are proposals** (§1): applied in offline evaluation under label, awaiting approver confirmation — especially Iron Prince’s rejected `Progression Fantasy` alternative.
- **Metadata persistence undecided** (§6): until a design is approved and migrated, import would drop the provenance-sidecar fields from the database (they remain in the seed file + mapping sidecar). Importing before that decision is acceptable only if the approver explicitly accepts DB-level loss of canonical URL / protagonist / power / status / language / platform / alternative titles.
- Synthetic-id tie order in offline evaluation approximates, but cannot exactly reproduce, post-import id assignment; re-run Gold-v2 against the real catalog after any approved import.

## 8. Changed files and compliance

Changed/added in this segment (all offline; no DB writes — verified: catalog still 3 books, themes still 0 rows after all runs):

- New: `backend/services/theme_aliases.py`, `backend/services/seed_catalog_mapping.py`, `tests/test_l2_quality_gate.py` (16 tests)
- Modified: `backend/services/recommendation_scoring.py` (weights + alias-aware theme matching), `backend/services/recommendation_service.py` (`rank_sort_key` + use), `backend/services/semantic_recommendation_service.py` (shared `rank_sort_key`), `tests/test_recommendations.py` (one exact-score assertion, derivation in-test)
- Disposable (temp, not repo): `l2_goldv2_eval_v2.py`, `l2_eval_result_v2.json`

Compliance: no imports/writes to any database; no migrations (design-only §6); no live/metered calls; `.env` untouched; `LIVE_RESEARCH_ENABLED` default unchanged; no commit/push; pre-existing uncommitted work preserved. The previously scheduled zero-cost `GET /usage` re-check remains scheduled separately and spends no credits.

**Stopped here for approval. No records imported.**
