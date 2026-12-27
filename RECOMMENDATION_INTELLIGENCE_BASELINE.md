# NovelNexus — Recommendation Intelligence Baseline (Phase 2A Audit)

Date: 2026-12-10 · Scope: read-only audit. No code, DB, `.env`, dependency, or
live-API changes were made. Working tree untouched (branch `main`, HEAD
`fdc7490`, all Phase-1/Tavily work still uncommitted as found).
Test spot-check this session: `test_recommendation_phase1.py` +
`test_recommendation_quality.py` = 23 passed; `git diff --check` clean.
(Full suite was 406 passed at end of Phase 1 on this same tree except the
documented safeguard edit, after which focused tests were re-run green.)

Labels: **CONFIRMED** = direct code/data/runtime evidence this session ·
**LIKELY** = strong indirect evidence · **UNKNOWN** = needs unavailable data.

---

## 1. Executive summary — root causes first

**Sky Pride and Cradle repeat because they are, effectively, the entire
catalog.** The local MySQL catalog contains **3 rows**: two editions of the
same work (*SKY PRIDE* id=1, *Sky Pride* id=7) and *Cradle* (id=8). Chroma
contains exactly the same 3 ids. No ranking algorithm can produce variety
from a 3-row, 2-work catalog; on 20 diverse offline benchmark prompts the
semantic path returned Cradle on **20/20 prompts** and a Sky Pride edition
on **19/20 prompts** (30 slots, including both editions side-by-side in 11
result lists).

Two further defects compound this:

1. **A confirmed hard-exclusion bypass by morphology.** Cradle's description
   says "cultivating power". The engine matches the avoid term `cultivation`
   by exact token, so Cradle passes every cultivation exclusion. On the
   flagship query Q45 ("Exclude cultivation, harem…") the semantic result
   was **only Cradle (19.84)** — the one returned book is the excluded-adjacent
   one. The duplicate edition id=7 (same work as the explicitly-cultivation
   id=1, but its own description lacks the token) also passes.
2. **The deterministic fallback returns nothing at all** on this catalog for
   a typical empty profile: all 3 books have **zero genres/tags/themes/tone/
   pacing**, and deterministic scoring needs a positive structured/text match
   against saved preferences. Baseline: 0 returned on 20/20 prompts.

Ranking is not the primary problem. With a 2-work pool, "the best match" is
usually one of those two works no matter what the weights are. Fix order
should therefore be: cheap correctness fixes (morphology, work-level dedupe)
→ catalog expansion to a balanced few hundred verifiable records → re-baseline
→ only then diversity/history mechanisms (meaningless on 3 rows).

---

## 2. P0 findings — suspected-cause table

| Suspected cause | Evidence found | Impact | Confidence |
|---|---|---|---|
| Catalog has only 3 rows / 2 distinct works | MySQL count=3 (ids 1,7,8); Chroma ids exactly {1,7,8} | **Dominant**: caps achievable variety/precision regardless of engine | CONFIRMED |
| Duplicate/alternate-edition records | id=1 "SKY PRIDE" (royalroad) + id=7 "Sky Pride" (manual), same author/work; both returned together in 11/20 semantic lists | Halves effective pool; looks like repetition; one edition can pass an exclusion its twin fails | CONFIRMED |
| Zero structured metadata locally | 0/3 books have genres, tags, themes, tone, pacing, or length_category | Deterministic scoring starved; genre/theme components always 0; everything rides on description text + embeddings | CONFIRMED |
| Morphology bypass of hard exclusions | `score_book(Cradle, avoid=[cultivation])` → score 100, avoided=[] because text token is "cultivating"; runtime Q02/Q45/Q46 semantic violations = Cradle ×3 | Directly caused the reported "Cradle despite exclude cultivation" | CONFIRMED |
| No recommendation-history / novelty mechanism | Grep of backend: no history, seen-before, novelty, diversity, or MMR code anywhere | Same titles can (and do) recur unboundedly across prompts/users | CONFIRMED (absence) |
| Semantic floor too permissive for tiny/short docs | Q01 hybrids only 8.75–29.37 yet all 3 pass the 0.65 cosine floor; generic queries return the whole catalog | Irrelevant-but-passing results; "filled" top-5 impossible to avoid at n=3 | CONFIRMED (observed) |
| Deterministic fallback requires positive preference match | 0/20 prompts returned anything (empty-profile user; no structured metadata to match) | Fallback path (incl. agentic failure) shows empty state instead of degraded results | CONFIRMED |
| External discovery is the only variety source, gated hard | Agentic external path exists (OpenLibrary/Tavily/web) but relevance+threshold+evidence gates; not run in this offline baseline | In live use, variety depends entirely on externals; local repeats persist underneath | LIKELY (code-traced; agentic baseline blocked) |
| Embedding/Chroma retrieval bias toward these titles | Their docs contain generic "fantasy/progression" vocabulary matching most queries; short docs → high cosine to generic queries | Contributes to rank-1 placement (Cradle rank 1 on Q01/Q45/Q46) | LIKELY |
| Genre over-weighting in scoring | Weights are 70% semantic / 30% deterministic; deterministic genre component is 0 locally (no genres) — genre is **not** over-weighted locally today | Low now; will matter after metadata backfill | CONFIRMED (not a current cause) |
| Scoring-weight defect as primary cause | Same weights return sensible ordering on synthetic tests; behavior on n=3 is dominated by pool size | Not supported as primary cause | CONFIRMED (ruled out as primary) |
| Agentic (LLM) ranking quality | Not measurable offline (no live LLM in this audit) | UNKNOWN — Crew-2 could amplify or dampen repetition in live use | UNKNOWN |

## 3. Sky Pride / Cradle investigation (per title)

| # | Question | SKY PRIDE (id=1 royalroad + id=7 manual duplicate) | CRADLE (id=8 manual) |
|---|---|---|---|
| 1 | In MySQL? | Yes — twice (ids 1, 7) | Yes — id=8 |
| 2 | In Chroma? | Yes, ids "1","7" | Yes, id "8" |
| 3 | Metadata | id=1: author Warby Picus, ext_id 107917, 307-char desc, explicit "immortality is pursued through cultivation", male Tian. id=7: same author, 577-char desc (hardship, ghost-grandpa ring), **no** cultivation/xianxia token. Both: 0 genres/tags/themes/tone/pacing | Author Will Wight, 91-char desc: "A progression fantasy series about a young man cultivating power in a world of sacred arts." 0 structured metadata |
| 4 | Retrieval path | Semantic `rank_books` (baseline); agentic Chroma tool (code-traced, not run) | Same |
| 5 | Pool frequency (semantic baseline, 20 prompts) | 30 slots total; ≥1 edition on 19/20 prompts; both editions together on 11 | 20/20 prompts (every single one) |
| 6 | Semantic/hybrid score example | Q01: id=1 10.82, id=7 8.75 | Q01: 29.37 (rank 1); Q46: 36.41 (rank 1) |
| 7 | Agentic score | NOT RUN — requires live LLM (blocked offline) | NOT RUN |
| 8 | Score components | 70% semantic dominates; deterministic ≈0 (empty profile, no structured metadata, no genre words in id=7 desc) | 70% semantic + deterministic from "progression fantasy" words in its 91-char desc |
| 9 | Hard constraints | id=1 correctly rejected on cultivation queries; id=7 **passes** (same work, token absent) | **Passes all cultivation exclusions** ("cultivating" ≠ "cultivation" token) |
| 10 | Rank before/after selection | id=1 rank 2, id=7 rank 3 on Q01; final selection = same order (no rerank diversity) | Rank 1 on Q01/Q45/Q46; sole result on Q45 |
| 11 | History/seen penalty | None exists | None exists |
| 12 | Why it outranks others | There are no others: pool = 3 rows / 2 works. Short generic docs clear the 0.65 floor on almost any fantasy query | Same, plus its one-line description is dense with query keywords ("progression fantasy", "power") |

**Verdict:** repetition is CONFIRMED structural (catalog size + duplication),
amplified by a CONFIRMED morphology bypass and the absence of any history
mechanism. It is **not** primarily a weights bug.

---

## 4. Catalog statistics and metadata quality (read-only audit, 2026-12-10)

| Metric | Value |
|---|---|
| Total books | **3** (ids 1, 7, 8) |
| With usable description (non-empty) | 3/3 (91–577 chars) |
| With structured genres / tags / themes | **0/3 / 0/3 / 0/3** |
| With tone / pacing / length_category | 0/3 each |
| With author | 3/3 |
| With external_id or cover | 2/3 |
| Duplicate title groups | 1 (Sky Pride ×2 editions) |
| Source distribution | manual 2, royalroad 1 |
| Fantasy-genre books | **0** (no genre records exist at all) |
| Keyword presence (description/text heuristic) | cultivation\|xianxia\|wuxia: 1 book; progression terms: 1; harem/flat others: 0 |

**The decisive number:** genuinely eligible, adequately documented *distinct
works* after the flagship Q45 exclusions = **0**. After a keyword-based
exclude-cultivation/harem screen, 2 rows remain — but they are (a) the second
edition of the very work just excluded and (b) Cradle, whose description uses
"cultivating". The catalog cannot satisfy a no-cultivation progression request
at all today; external discovery is the only possible source.

**Metadata schema reality:** there is **no protagonist column and no
power-system column** in the `books` model. Protagonist gender/personality and
power mechanics exist only implicitly inside free-text descriptions.

| Field needed by engine/users | Verified (stored) | Inferred (text only, unreliable) | Unknown |
|---|---|---|---|
| Protagonist gender | — | pronouns/names in description ("young man", "Tian is a boy") | no structured value; female-protagonist detection is guesswork |
| Protagonist personality | — | adjectives in description/reviews (ephemeral agentic evidence only) | no stored data |
| Premise | description text (3/3, short) | — | chapter-level premise: none |
| Power progression mechanics | — | keywords ("cultivation", "levels") in description | no taxonomy |
| Ability theft/absorption | — | keyword presence (0 books match) | no data |
| Cultivation / harem / romance flags | — | keyword presence in text/tags (tags empty) | no flags; morphology-sensitive |
| Mystery/conspiracy, politics | — | keyword presence (0 books) | no data |
| Writing quality | — | Royal Road ratings only as ephemeral agentic evidence, never stored | no stored ratings/reviews |
| Pacing | column exists, 0 populated | — | unknown for all |

Genre/subgenre distribution cannot be reported: there are no genre records.
Over/under-representation question answers itself: the catalog is 100%
progression-fantasy-adjacent Chinese/Western cultivation-adjacent titles
because those are the only 2 works ever imported for testing.

---

## 5. Pipeline findings (current Phase-1 code, traced)

Both UI pages POST `/recommendations/search`; server flags pick the mode
(agentic → semantic → deterministic). Phase-1 current-query exclusions are
extracted once (`query_preferences.extract_query_exclusions`) and merged in
**every** mode — verified in code and by the Phase-1 integration tests, and
re-confirmed at runtime for semantic mode in this baseline (Q45 correctly
rejected id=1). Stage-by-stage:

| Stage | Implementation | In → Out | Failure modes | Tested? |
|---|---|---|---|---|
| Query parsing (exclusions) | `query_preferences.py` deterministic extractor + LLM extraction (agentic only) | query → `content_to_avoid` terms | morphology ("cultivating"), "non-X fantasy" phrasing, synonyms outside alias map | Yes (Phase 1, 23 tests spot-checked green) |
| Saved-profile merge | `merge_preferences` / `merge_content_to_avoid` | saved prefs + query terms → one dict | none known | Yes |
| DB retrieval | `get_recommendation_context` (excludes user library) | MySQL books (3) | pool size = catalog size | Yes |
| Chroma retrieval | `ChromaBookIndex.search` (agentic local selection) + `sync_books` per request | query embedding → ids/similarities | index mirrors the same 3 ids; sync cost per request | Partial (mocked) |
| External discovery | OpenLibrary `external_search`, Tavily search/extract, web discovery (agentic only) | queries → ExternalCandidates | relevance gate rejects most; Tavily evidence heuristic | Partial (mocked; no live calls made) |
| Dedup | external candidate_id dedup only | merged externals | **no work-level dedupe for local editions** (id=1+id=7 both survive) | No (gap) |
| Evidence validation | evidence gate (external), `build_evaluation_input` (local) | candidates → Crew-2 inputs | local title-only books have no gate; snippet boilerplate counts as evidence | Partial |
| Hard filtering | `score_book` / `score_external_candidate` hard reject | candidates → eligible | stem/morphology bypass (CONFIRMED) | Yes (except morphology) |
| Scoring | semantic 70% + deterministic 30% (local); evidence-model external | eligible → hybrid scores | deterministic component = 0 without metadata/profile (CONFIRMED empty fallback) | Yes (synthetic) |
| Ranking | sort by hybrid; agentic Crew-2 exact-once LLM rerank | scores → order | Crew-2 quality unmeasured offline | Partial |
| Diversity/history | — | — | **does not exist** | n/a |
| Final selection | top-`limit` slice | order → response | duplicates consume slots (11/50 semantic slots) | Yes |
| Frontend display | Streamlit pages render returned order/scores | response → UI | UI implies Discover≠agentic even when flags make them identical (documented earlier) | Manual only |

---

## 6. Benchmark summary (`RECOMMENDATION_BENCHMARK_PHASE2.json`)

50 prompts, 12 categories (progression 5, political/mastermind 5,
mystery/conspiracy 5, ability acquisition 5, intelligent/charismatic 4,
overpowered+humor 4, academy 4, dark/emotional 4, adventure/exploration 4,
broad discovery 4, strict exclusions 3, less-obvious 3). Each entry carries
query, expected structured preferences, mandatory requirements, hard
exclusions, soft preferences, desired count (5), relevant categories,
`eligible_in_current_catalog`, graded gold labels, and evaluation criteria.

Gold discipline: grades exist **only** for the 3 audited catalog rows from
description evidence (e.g. Q45: Cradle=0, Sky Pride=0; Q01: both=2; Q33:
Sky Pride=2). Every other prompt is `gold_status=unavailable` — **no titles
were invented**. `eligible_in_current_catalog` is `no_local` for 41/50
prompts, `partial`/`partial_duplicate_only` for 4, `yes` only where the
3-row catalog genuinely contains a match.

## 7. Baseline results (20 prompts × {deterministic, semantic}; agentic NOT RUN)

Deterministic (both flags off, empty-profile user):
**0 returned on 20/20 prompts** — empty-result rate 100%. Cause (CONFIRMED):
profile has 0 preferred genres and 0 preference keys, and all books lack
structured metadata, so every `score_book` positive component is 0 and the
`score<=0` filter empties the list. This is also the agentic-failure fallback
path, i.e. **today's safety net returns nothing**.

Semantic (hybrid, real FastEmbed, offline):
50 slots returned (2.5/prompt of a 3-row pool), Cradle on 20/20 prompts,
Sky Pride editions 30 slots (both editions together in 11 lists),
measured hard-exclusion violations **3** (all Cradle via `cultivating`:
Q02, Q45, Q46), evidence coverage 100% (all rows have descriptions — trivially,
at n=3), duplicate-title slots 11/50 (22%).

Agentic: **NOT RUN** — requires a configured live LLM; no live calls were
made in this audit (blocker recorded, §12).

## 8. Metrics and measurement limitations

| Metric | Deterministic | Semantic | Agentic |
|---|---|---|---|
| Precision@5 | NOT MEASURABLE (0 returned; gold labels exist for ≤3 rows) | NOT MEASURABLE beyond Q01/Q45/Q46 hand grades | NOT MEASURABLE (not run) |
| nDCG@5 | NOT MEASURABLE | NOT MEASURABLE (same) | NOT MEASURABLE |
| Hard-exclusion violation rate (measured detector) | n/a (0 returned) | 3/50 slots = 6.0%; 3/20 prompts affected | UNKNOWN |
| Evidence coverage | n/a | 100% of returned (3/3 rows have descriptions) — vacuous at n=3 | UNKNOWN |
| Duplicate rate | n/a | 22% of slots (edition duplicates) | UNKNOWN |
| Empty-result rate | **100%** | 0% | UNKNOWN |
| Avg eligible/returned per query | 0 | 2.5 (pool-capped) | UNKNOWN |
| Top-title frequency | — | Cradle 20/20 prompts; Sky Pride ≥1 edition 19/20 | UNKNOWN |

Precision@5/nDCG@5 are explicitly **NOT MEASURABLE** today: a meaningful
gold set needs a labeled catalog of hundreds of books (§6 labels 2 works).
Manufacturing labels for uncatalogued titles would fabricate the metric.

Repetition judgment: Cradle/Sky Pride repeats are mostly *appropriate* under
the current pool (they are the only candidates), except the 3 measured
cultivation violations and the 11 duplicate-edition slots, which are pure
loss. Suppression of better alternatives cannot be assessed — there are no
local alternatives to suppress; externally discovered superior candidates
exist only in the un-run agentic path.

---

## 9. Diversity analysis (design only, no implementation)

Today there is **no** novelty/history/diversity mechanism (CONFIRMED by grep).
Proposed controlled design, in order of safety:

1. **Work-level grouping first (not "diversity"):** group editions by
   normalized title+author (or external work id when available); surface at
   most one edition per work per list, choosing the best-evidenced edition.
   Pure correctness, zero relevance risk.
2. **Intra-list reranking (MMR-lite):** after hard filtering and scoring,
   greedily select with a mild redundancy penalty based on shared
   genre/tag/title-token overlap. Penalty applies only to reorder *within*
   near-tied scores (e.g. within 10% hybrid), never overriding hard
   constraints or large relevance gaps — a genuinely best book still wins.
3. **History-aware novelty (mild, per-user):** persist recommendation
   impressions (book_id, shown_at, query hash); apply a small decayed penalty
   for books shown in the last K sessions. Never blacklist: penalty must be
   small enough that a grade-3 match still ranks top. Requires a new table
   (schema change — separate approval).
4. **Exploration slot:** optionally reserve the last slot of a top-5 for the
   highest-evidence candidate outside the user's recent history. Evaluate
   against benchmark Precision@5 guardrail before enabling.

Evaluation: re-run §6 benchmark measuring P@5/nDCG@5 (once gold labels exist
for a ≥150-book catalog), repetition@5 across prompts, and duplicate rate.
Accept a diversity change only if P@5 does not drop >2 points while
cross-prompt title-frequency concentration (top-1 share) falls materially.
Random shuffling is explicitly not proposed.

## 10. Catalog expansion plan (no imports performed)

Priority order is *verifiability*, not size. Target: 150–300 books balanced
across at least the 12 benchmark categories, each with mandatory fields
below; unknown fields stay unknown (never AI-guessed).

| Source | Realistically collectible | Access today | Limitations / legality notes |
|---|---|---|---|
| Open Library (API) | title, author, description (often present), subjects≈tags, cover, external ids | Already integrated (`external_book_source.py` live in agentic path; mocked in tests). No key needed | Description coverage patchy; subjects are user-generated and noisy; import via API is within their terms for catalog data |
| Royal Road (API.SH / feeds) | title, author, description, tags, genres, rating, followers, status | Evidence adapter already exists in code (`royalroad` source rows; evaluation evidence path). Key-gated API.SH | API terms restrict bulk scraping; use official API endpoints with key + rate limits, not page scraping |
| Scribble Hub | title, author, description, tags/genres via series pages | Public pages; no official API found in repo | Site terms/robots and Cloudflare/challenge risk make automated bulk collection legally/technically fragile — LIKELY unsuitable for bulk import without permission; single-record manual adds via existing `POST /books/` are the safe route |
| Novel Updates | title, author, description, genre/tag lists, type/status | Public pages; no adapter in repo | Same fragility as Scribble Hub (terms, anti-bot). Treat as manual-curation source list, not a scraper target |
| Manual curation (existing `POST /books/`) | everything, with human-verified fields | Works today | Slow; but with mandatory-field validation (§11 P1) it produces the highest-quality seed set |

**Mandatory at import:** title + author; synopsis/description (≥140 chars or flagged thin);
≥1 genre from a controlled vocabulary; ≥2 tags/themes from controlled vocabulary;
source + source URL/external_id; provenance (`metadata_provenance`) and a confidence
level. **May remain unknown:** protagonist gender/personality, power-system subtype,
pacing — stored only when the source text evidences them, ideally as controlled-vocab
tags (`male_protagonist`, `ability_theft`, `cultivation`, `harem`, `mystery`, …)
rather than free inference. Recommended controlled tag vocabulary (~30 tags) should be
defined before bulk import so the §6 benchmark categories are representable.

Balance targets per category (of ~200): progression 30, political 20, mystery 20,
ability-acquisition 20, clever-protagonist 15, overpowered-comedy 15, academy 20,
dark/emotional 20, adventure 20, general/broad 20. Deliberately include
non-cultivation progression, female-protagonist, and non-English-origin variety so
hard-exclusion queries have a real eligible pool.

---

## 11. Prioritized improvement plan

| Priority | Proposed fix | Root cause addressed | Expected impact | Effort | Risk | Evidence |
|---|---|---|---|---|---|---|
| P0 | Stem-aware avoidance matching (`cultivating/cultivate` ≈ `cultivation`; guarded token variants) | CONFIRMED Cradle bypass on Q02/Q45/Q46 | Eliminates the exact reported failure class; Q45 sole-result anomaly | S (hours) | Low–Med (false positives like "cultivated tastes" — mitigate with word-boundary stem list) | Baseline per-book check + runtime violations |
| P0 | Work-level dedupe in ranking (one edition per title+author group per list) | CONFIRMED 11/50 duplicate slots; id=7 evades id=1's exclusion | Frees slots, removes twin-edition absurdity | S–M | Low | Catalog audit + semantic baseline |
| P0 | Catalog expansion to 150–300 balanced, mandatory-field records (Open Library API + Royal Road API.SH + curated manual adds; controlled tag vocab) | CONFIRMED 3-row/2-work catalog — the dominant cause | Largest possible quality/variety jump; makes §6 benchmark measurable | M (data work, days) | Low (additive data; no code risk) | §4 audit; Q45 genuinely-eligible = 0 |
| P0 | Deterministic fallback usefulness: extract soft query prefs deterministically (genre/theme keywords) and/or fall back to semantic-lite when profile is empty | CONFIRMED 0/20 empty (also the agentic-failure net) | Fallback stops being a dead end for new/empty profiles | S–M | Low | Baseline deterministic run |
| P1 | Import-time metadata validation (reject/flag records missing description/genres/tags; surface evidence-confidence in UI) | 0/3 structured metadata today; prevents recurrence | Keeps expanded catalog scoreable; enables evidence coverage metric | S | Low | §4 audit |
| P1 | Similarity-floor recalibration on the expanded, labeled catalog (0.65 was set for MVP) | CONFIRMED generic queries pass everything at n=3 | Precision gain once pool is real | S (measure) | Med (floor too high → empties) | Q01 hybrids 8.75–29 |
| P1 | Diversity rerank (MMR-lite within near-ties) + mild per-user history penalty with impression logging | No mechanism exists (CONFIRMED absence) | Cuts cross-prompt repetition without touching relevance winners | M | Med (needs guardrail metrics; history needs new table → schema approval) | Grep absence; §7 frequencies |
| P2 | Agentic baseline run + Crew-2 ranking-quality evaluation (needs live provider decision) | UNKNOWN whether LLM rerank helps/hurts repetition | Completes the mode comparison; may justify external-discovery investment | S (run) / M (eval) | Low (cost-capped calls) | §7 blocker |
| P2 | External-discovery quality pass (relevance gate tuning, Tavily provenance already fixed in P1) measured separately from local ranking | LIKELY externals currently carry all variety | Long-tail coverage for niche queries (Q48–Q50) | M | Med | Code trace; SKY/Cradle rows show externals are the only growth path today |
| P3 | Learned reranking / personalization beyond profile+history | Speculative | Unknown until P0–P1 data exists | L | High | No evidence yet — defer |

**Sequencing rationale:** the two small code fixes (P0 stem, P0 dedupe) go
first because they are hours of work and remove *confirmed* wrong results —
but they cannot create variety from 2 works, so they must not be mistaken for
the fix. Catalog expansion (P0) is the largest impact and is mostly data work
with near-zero code risk; everything measurable (floor recalibration,
diversity, agentic eval) depends on it. Diversity before catalog growth would
be optimizing the order of 3 books. No rewrite is warranted: the pipeline
stages are sound once fed data and the two confirmed defects are patched.

## 12. Risks and unresolved questions

1. **Agentic mode unmeasured (blocker):** no live LLM was configured/called in
   this audit, so Crew-1 extraction quality, Crew-2 reranking, Chroma-tool
   selection behavior, and the entire external-discovery path have **zero**
   runtime evidence here. All agentic conclusions are code-traced only.
2. **Gold labels nearly absent:** Precision@5/nDCG@5 cannot be computed until
   the expanded catalog is human-labeled (est. 150–300 books × benchmark
   categories). Current grades cover 2 works.
3. **Which edition is canonical?** id=1 (Royal Road, explicit cultivation) vs
   id=7 (manual, longer description): dedupe policy must pick by evidence
   quality and source provenance, and decide whether merging editions' fields
   is acceptable (provenance risk).
4. **Stem matching false-positive budget:** how aggressive should stemming be
   ("cultivated" as in refined manners)? Needs the P0 fix to ship with tests
   on negated/benign usages.
5. **External-source legality/robustness:** Scribble Hub/Novel Updates bulk
   collection is LIKELY not viable under site terms/anti-bot measures; the
   plan assumes API/manual routes only. Royal Road API.SH key/terms need
   confirmation at implementation time.
6. **Empty-profile deterministic emptiness** may also affect real users with
   sparse profiles; prevalence unknown (only 1 local user inspected).
7. **Catalog provenance of ids 1/7/8** (who imported, when) is not recorded in
   the schema beyond `source`; created_at exists but import-batch grouping is
   not modeled.

---

*Deliverables this phase: this report + `RECOMMENDATION_BENCHMARK_PHASE2.json`
(50 prompts). No implementation performed. Awaiting explicit approval.*
