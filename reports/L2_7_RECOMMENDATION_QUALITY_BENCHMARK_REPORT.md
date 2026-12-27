# Phase L2.7 — Recommendation Quality Benchmark Report

Date: 2026-12-11
Status: **PASS WITH LIMITATIONS** (offline; no live calls; no benchmark-specific tuning)

## Method

Evaluator: `C:\Users\USER\AppData\Local\Temp\kilo\l27_eval.py` (temp, outside repo),
same methodology as the L2.1 v2 evaluator: production `score_book` (now
metadata-aware) + `rank_sort_key` + `dedupe_ranked_items` over the **real 49-book
MySQL catalog** (SELECT-only, rollback). Gold-v2: 14 prompts, 26 expected matches.
Metrics: strict/inclusive P@5, expected recall, MRR, **nDCG@5** (graded:
expected=2, acceptable=1), constraint violations, raw duplicate slots (pre-dedupe
top-5), indeterminate rate (rank5–6 inside an identical-evidence tie group),
empty-result rate. Representative-query smoke: `l27_smoke.py` (10 shapes).
No synthetic metadata: books are the real DB rows including `book_details`/tags.
Original L2.1 results preserved at `...\Temp\kilo\l2_eval_result_v2.json` and
compared below. No benchmark tests exist inside the pytest suite (benchmark is
JSON + external evaluators); full-suite results in Validation.

## Aggregate: L2.7 (real catalog) vs L2.1 baseline (46 transient seed books)

| Metric | L2.1 baseline | L2.7 now | Δ |
|---|---:|---:|---|
| Strict P@5 (mean) | 0.3143 | **0.3143** | 0 |
| Inclusive P@5 (mean) | 0.4857 | **0.5286** | +0.043 |
| Expected recall | 0.8571 (22/26) | **0.8571 (22/26)** | 0 |
| MRR | 0.5476 | **0.4999** | −0.048 |
| nDCG@5 | — (not computed) | **0.7574** | new baseline |
| Constraint violations | 0 | **0** | 0 |
| Raw duplicate slots | 0 | **0** | 0 |
| Indeterminate prompts | 12/14 | **12/14 (0.857)** | 0 |
| Empty-result prompts | — | **0/14 (0.0)** | — |

### Explaining the deltas (no score inflation attempted)

- **Strict/recall unchanged:** the same 22 of 26 expected matches land in top-5.
  The 2 persistently missed prompts are G2-11/G2-12 (exclusion-dominated prompts
  whose expected titles are generic Fantasy books tied with dozens of identical-evidence
  Fantasy rows — an indeterminate tie-group artifact, unchanged from L2.1).
- **MRR −0.048** is entirely G2-05: expected leader Azarinth Healer moved #1→#3
  because Poppy War and Fourth Wing now structured-match the same preference via
  verified `book_details` female-protagonist metadata (previously weaker
  text-fallback evidence), forming a 100-point tie resolved by the production
  evidence-breadth/id tie-break. Same retrieved set, different order inside a tie —
  a ranking-tie limitation, not a retrieval loss (P@5/recall unchanged).
- **Inclusive P@5 +0.043:** acceptable matches surface more often in top-5
  (e.g. G2-01 acceptable Azarinth still present; G2-05 acceptable set now fully
  represented — see per-prompt table in evaluator JSON).
- Corpus change (46 transient → 49 real, incl. manual Sky Pride ×2 + Cradle) also
  inserts SKY PRIDE at G2-01 #2; duplicates still 0 after dedupe, violations still 0.
- **Indeterminate rate remains 12/14:** Gold-v2 prompts are mostly genre/theme
  shaped; at 49-book scale many candidates share identical evidence vectors, so the
  rank-5/6 cutoff is arbitrary within tie groups. Metadata matching (L2.5) does not
  discriminate these prompts because they don't query protagonist/power/platform
  dimensions. This is the dominant remaining ranking limitation (see below).

## Representative queries (production scorer, real catalog, with evidence)

| Query | Returned | Top result(s) | Violations | Notes |
|---|---:|---|---|---|
| Male protagonist | 27 | We Are Legion 100 (`book_details`) | 0 | L2.3: returned **0**. All 27 verified male records |
| Female protagonist | 4 | Poppy War / Fourth Wing 100 (`book_details`); Azarinth via theme | 0 | Exactly the 4 verified female records |
| Academy + Magic academy | 5 | Will of the Many, Novice, Atlas Six, Iron Prince (characteristics text), Harry Potter — all 50.0 | 0 | Iron Prince now legitimately matches via verified characteristics mentioning its academy |
| Time loops | 1 | The Perfect Run 100 | 0 | Correct singleton |
| Progression Fantasy (genre) | 2 | **Defiance of the Fall 100 (genre-equivalence, verified)**; Cradle 100 (description fallback) | 0 | L2.3: Cradle only. Iron Prince correctly absent |
| Mystery + male protagonist + murder investigation | 29 | **Storm Front 100** — all three components evidenced (genre + protagonist metadata + theme) | 0 | L2.3: 71.43 with protagonist inert |
| Platform royal road | 2 | Defiance of the Fall, Azarinth Healer 100 (`book_details` platform) | 0 | Exactly the 2 verified Royal Road records |
| Exclude cultivation (Fantasy) | 35 | Uprooted et al. 100 | **0** (4 hard-excluded: SKY PRIDE, Sky Pride, Cradle, Defiance) | Hard-avoid intact after L2.5/L2.6 |
| Mystery/conspiracy | 5 | Snow Crash 57.14 (Conspiracy theme) | 0 | Sparse but correct |
| Unsupported metadata ("underwater basket weaving") | **0** | — | 0 | Empty result, no fabricated matches |

## Catalog limitations vs ranking limitations

**Catalog limitations** (data, not algorithm): manual records ids 1/7/8 have no
genres/themes/tags/details (Cradle/Sky Pride reachable only by text); PF genre
assigned to 0 books (match-time equivalence covers Defiance only); tone/pacing/length
empty on all imported books; 71/89 themes are singletons; Fantasy umbrella covers
36/49 books; only 1 Mystery-genre book; 12/14 prompts tie at the cutoff because
evidence vectors genuinely coincide at this catalog size.

**Ranking limitations** (algorithm): identical-evidence ties resolve by
(matching count, genre count, book id) — arbitrary within tie groups (G2-05 MRR
effect; G2-11/G2-12 strict-zero despite correct exclusions); voice/quality signals
beyond structured metadata are not modeled deterministically.

Metrics sufficiently supported by labels: all reported metrics use the existing
expected/acceptable labels; nDCG uses them as graded relevance (2/1). No labels
were invented. The 20-query Phase-2 benchmark (`RECOMMENDATION_BENCHMARK_PHASE2.json`)
was not re-run as a headline metric because Gold-v2 supersedes it for this corpus
(its gold was Sky Pride/Cradle only, both still present and behaving identically).

## Validation

- Benchmark runs: Gold-v2 evaluator exit 0 (14 prompts over 49 books); smoke exit 0.
- **Full suite: 537 passed**; `git diff --check` exit 0.
- No benchmark-specific hard-coding, no scorer changes made for benchmark outcomes;
  L2.5/L2.6 rules are general metadata/policy rules with unit tests.
- Original L2.1 result files preserved unmodified for before/after comparison.
