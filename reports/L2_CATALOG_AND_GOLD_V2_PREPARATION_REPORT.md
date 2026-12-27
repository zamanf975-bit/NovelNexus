# Phase L2 — Catalog Preparation and Gold-v2 Benchmark Report

Date: 2026-12-10
Scope (approved): strictly offline-first. Inspect/prepare the 46 verified seed records, exclude the 4 partials, schema mapping + validation + dedupe + import dry-run, build the Gold-v2 benchmark, run offline recommendation evaluations (Precision@5, constraint violation rate, duplicate rate, ranking quality). **No actual database import** — that awaits separate approval after this report.
Constraints honored: zero metered/live API calls (fully offline; no Tavily/Exa/Groq/OpenRouter), `LIVE_RESEARCH_ENABLED` untouched (still default-off), no `.env` access, no schema migrations, no Supabase/Next.js/deployment changes, no commit/push, existing uncommitted work preserved.

**Status: PREPARED — ready for import decision. Import itself NOT performed.**

## 1. Seed inspection

Source: `data/catalog_seed_50.json` (50 records). Verification split confirmed programmatically:

- **46 `verified`** — in scope.
- **4 `partially_verified` — excluded from all L2 preparation and evaluation:**
  - A Deadly Education — Naomi Novik
  - Mother of Learning — Domagoj Kurmaic
  - Shadow Slave, Book 1 — Guiltythree
  - The Three-Body Problem — Cixin Liu

Each verified record carries: `work_id, canonical_title, alternative_titles, author, original_language, publication_status, genres[], themes[], synopsis, protagonist_gender, protagonist_characteristics, power_system, platform, canonical_url, metadata_url, cover_url, source_id, source_name, verification_status, confidence, verified_at, notes`.

Current catalog baseline (read-only snapshot, 2026-12-10): 3 books — `SKY PRIDE` (id 1, source `royalroad`), `Sky Pride` (id 7, source `manual`) — a pre-existing cross-source duplicate pair that work-level dedupe exists to collapse — and `Cradle` (id 8, manual). Genres in DB: 5 (`cultivation`, `Fantasy`, `Progression`, `Progression Fantasy`, `Survival preferred genres`); themes: 0; tags: 0.

## 2. Schema mapping (seed → Book / BookCreate)

| Seed field | Target | Mapping / decision |
|---|---|---|
| `canonical_title` | `Book.title` | direct |
| `author` | `Book.author` | direct |
| `synopsis` | `Book.description` | direct (all 46 verified have synopses) |
| `source_name` ("Open Library") | `Book.source` | **proposed `open_library`** — decision for approval (§8) |
| `source_id` (e.g. `/works/OL17352669W`) | `Book.external_id` | **proposed final path segment** (`OL17352669W`) — decision for approval (§8) |
| `cover_url` | `Book.cover_url` | direct; null allowed |
| `genres[]` | `Genre` rows via get-or-create by slug (`book_service._get_or_create_terms` semantics) | direct |
| `themes[]` | `Theme` rows via get-or-create by slug | direct |
| — (no seed tags) | `Book.tags` | **empty in core mapping.** Proposed tag encoding from `protagonist_gender` (female/male/ensemble), `platform` (when known), and power-system keywords (cultivation/LitRPG/system/time-loop) is computed per record in the dry-run output but **not applied** — pending approval (§8) |
| — | `tone`, `pacing`, `length_category` | left `null`; seed has no data, nothing invented |
| `alternative_titles, original_language, publication_status, protagonist_gender, protagonist_characteristics, power_system, platform, canonical_url, metadata_url, confidence, verified_at, notes` | — | **no columns exist; dropped at import.** Preserved losslessly in the seed file of record. `canonical_url` loss is worth noting: the catalog would hold no source link per book unless a column is added later (schema change = separate approval) |

Uniqueness: `books` has `UNIQUE(source, external_id)`, satisfied by construction under the proposed mapping (all 46 `source_id`s distinct).

## 3. Validation (BookCreate-equivalent, computed offline)

Replicated `backend/schemas/book.py` constraints exactly: title 1–255 chars, author ≤255, cover_url ≤500, source ≤100, external_id ≤255, genres/themes ≤30 entries each, tags ≤40, every metadata name 1–80 chars with non-empty slug, description present.

Result: **46/46 pass, 0 errors.** Two warnings (known from Phase 2C): `Iron Prince` and `The Perfect Run` have empty `genres[]`. All descriptions ≥50 chars; cover URLs https.

## 4. Deduplication

- **Within seed:** normalized (title, author) keys, `external_id` keys, and pairwise `work_dedupe.same_work` over all 46 — **0 duplicates**.
- **Vs. existing catalog:** normalized title+author, `(source, external_id)`, and `same_work` against the 3 current books — **0 collisions** (verified: seed contains no Sky Pride/Cradle).
- Note on parity: today’s `create_book` duplicate check is same-source-scoped for title/author; the dry-run applied the stricter cross-source checks above. Under either semantics the outcome is identical (0 collisions).

## 5. Import dry-run outcome (no writes performed)

Disposable dry-run script (`l2_import_dryrun.py`, temp dir; SELECT-only session, rollback; writes only a temp JSON summary):

- **46 READY, 0 SKIP, 0 ERROR**; 4 partials excluded (§1); 2 genre-less warnings (§3).
- Term impact if imported as mapped: **13 new Genre terms** (`Action & Adventure, Adventure, Epic, Epic Fantasy, Hard Science Fiction, High Fantasy, Historical, LitRPG, Mystery, Romance, Science Fantasy, Science Fiction, Urban Fantasy` — `Fantasy` already exists) and **91 new Theme terms** (themes table is currently empty).
- Vocabulary quality flag: the 91 themes contain near-duplicates that slug get-or-create will *not* merge — e.g. `Quest` vs `Quests` vs `Rescue quest`; `Magic` vs `Magic school` vs `Magic academy` vs `Magic and monsters`. Alias normalization pass recommended before import (§8); scoring impact demonstrated in §7 (G2-04).

## 6. Gold-v2 benchmark

File: `RECOMMENDATION_BENCHMARK_GOLD_V2.json` (repo root, mirroring `RECOMMENDATION_BENCHMARK_PHASE2.json`). 14 prompts, each with `preferred_genres`, `reading_preferences` (themes/tones/pacing/length/content_to_avoid in production shapes), `expected_matches`, `acceptable_matches`, `excluded_titles`, and an `evidence_basis` citing the seed fields that justify the gold labels. Coverage: cultivation/LitRPG progression, game-world traps, epic fantasy, magic academy, female protagonist, dragons, hard-SF survival, heist/thieves, villain protagonist, fae romance, two hard-exclusion prompts (no cultivation; no romance), a single-expected time-loop probe, and ensemble SF/AI.

Evaluation criteria (also embedded in the benchmark file): production `score_book` called directly on transient Book objects built from the dry-run mapping; violators (non-empty `avoided_matches`) hard-filtered exactly as production; sort score-desc/title-asc; `dedupe_ranked_items` applied; Precision@5 = expected-in-top5 / 5 (ceiling given set sizes is 26 expected slots / 70 = 0.371); expected-set recall; constraint violations = excluded titles or violators inside top5; duplicate rate on the pre-dedupe raw top5; ranking quality via MRR and expected-hit ranks.

## 7. Offline evaluation results (46-book simulated catalog, zero network/DB writes)

Aggregate over 14 prompts:

| Metric | Value |
|---|---|
| Precision@5 (strict, expected only) | **0.286** (ceiling 0.371 given gold set sizes → 77% of achievable) |
| Precision@5 (expected + acceptable) | 0.514 |
| Expected-set recall (macro) | 0.75 (20/26 expected hits micro) |
| Constraint violation rate | **0.0** (0 violations in any top5) |
| Duplicate rate (raw top5) | **0.0** |
| Mean MRR | 0.55 |

Per-prompt highlights (full top5s in evaluator output):

- **Excellent:** G2-01 cultivation (Defiance of the Fall #1), G2-08 heist (all 3 expected in top3), G2-09 villain (Overlord #1, Prince of Thorns #2), G2-10 fae romance (perfect top3), G2-02/G2-03/G2-06/G2-07/G2-14 all recall 1.0.
- **Exclusions behave correctly (G2-11, G2-12):** Defiance of the Fall hard-filtered under “no cultivation” (1 violator excluded); ACOTAR + Fourth Wing + Uprooted hard-filtered under “no romance” (Uprooted has a Romance theme — the engine was stricter than my gold `excluded_titles` list, correctly so). **But P@5 = 0 on both** — with only a genre preference (`Fantasy`) active, hundreds of books tie at the genre-only score and deterministic title tie-break fills the top5 alphabetically (ACOTAR, A Game of Thrones, Azarinth Healer…). Finding: exclusion-only prompts carry no discriminating signal for the lexical scorer; expected epic picks rank below the tie-fill. In production the semantic path would differentiate, but on lexical/catalog scoring alone these prompts are coin-flips.
- **G2-13 time-loop miss:** The Perfect Run (sole expected) absent from top5 despite a structured `Time loops` theme hit. Cause chain: it has **no genres** (dry-run warning), so it loses the genre category entirely; genre-category weight exceeds theme-category weight, letting generic Fantasy-genre matches outscore its perfect theme match. Concrete, quantified instance of category-weight dominance + missing-genre penalty.
- **G2-04 academy alias miss:** Harry Potter missed the top5 — seed theme is `Magic school`, prompt asked `Magic academy`/`Academy`; structured matching is exact-normalized with no alias family at the metadata layer (lexical expansions in scoring apply to free text, not theme-name equality). Atlas Six (#1) and The Novice/Will of the Many (acceptable) carried the prompt to recall 0.5.
- **G2-05 female protagonist:** Azarinth Healer #1 via structured theme (recall 1.0), but ACOTAR/Fourth Wing/Poppy War scored only via genre tie-fill — the pending tag-encoding decision (§2) is exactly what would make this preference discriminating. The evaluation thus measures the cost of shipping import *without* tag encoding.

Bottom line: on the mapped 46-book corpus the production lexical scorer is strong whenever preferences name structured metadata that exists verbatim (recall 1.0 on 11/14), perfectly safe on hard constraints and duplicates, and weak in three specific, fixable ways: (a) tie-fill under single-category preferences, (b) genre-weight dominance over theme-only matches (compounded by genre-less records), (c) no alias normalization for near-duplicate theme names.

## 8. Recommendations and decisions requested before import

1. **Approve mapping constants:** `source = "open_library"`, `external_id` = Open Library work key (final segment of `source_id`). (Alternative: keep `source="manual"` — not recommended; loses provenance and external-id uniqueness value.)
2. **Approve or reject tag encoding** from `protagonist_gender`/`platform`/power keywords (§2). Recommendation: approve — G2-05 shows the preference is currently non-discriminating without it; encoding uses only seed-verified values.
3. **Backfill genres** for `Iron Prince` and `The Perfect Run` from their synopses/themes (human-reviewed values only; G2-13 quantifies the cost of leaving them empty) — or import as-is with the known ranking handicap.
4. **Theme alias normalization pass** before import (Quest/Quests, Magic school/Magic academy families) — G2-04 quantifies the cost of skipping it. Small, explicit alias table; no other data changes.
5. Accept the §2 dropped-fields list (no columns for canonical URL/protagonist/power/status/language) or defer import until a schema-extension decision. No schema change is proposed in L2.
6. On approval of 1–5: separately approved actual import (transactional, via existing `book_service.create_book` semantics), followed by re-running Gold-v2 against the real imported catalog (including a Chroma reindex decision) and re-checking that Sky Pride/Cradle dedupe behavior is unchanged.

## 9. Compliance confirmations

- **Actual database import: NOT performed.** Dry-run used SELECT-only queries + rollback; evaluation used transient in-memory objects; no `db.add`/commit anywhere; catalog counts unchanged (3 books).
- Zero live/metered API calls of any kind (no Tavily/Exa/Groq/OpenRouter/embedding downloads); evaluation is pure local scoring code.
- `.env` never accessed; no configuration changed; `LIVE_RESEARCH_ENABLED` remains default-off; no schema migrations; no commit/push; all pre-existing uncommitted work preserved (working tree changed only by this report, `RECOMMENDATION_BENCHMARK_GOLD_V2.json`, and the previously-scheduled zero-cost `/usage` re-check, which is a free GET with no credit spend — scheduled separately for ~4h after this session segment).
- Deliverables: this report; `RECOMMENDATION_BENCHMARK_GOLD_V2.json`; disposable scripts/results in temp (`l2_import_dryrun.py`, `l2_dryrun_result.json`, `l2_goldv2_eval.py`, `l2_eval_result.json`, `l2_catalog_snapshot.py`).

**Stopped here for approval. No records imported.**
