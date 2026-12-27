# Phase L1 — Live Smoke Test Report

Date: 2026-12-10
Scope approved by user: narrowly capped, non-production smoke test; hard budget **10 Tavily credits total**; reconcile ledger vs. Tavily dashboard counters; verify quota exhaustion, concurrent reservations, idempotent settlement, timeout handling, failure isolation. Stop if billing differs or budget is exhausted. No default enablement, no production config change, no `.env` access/modification, no seed import, no L2, no migrations, no commit/push.

## Verdict: **FAIL**

The failure is narrow and specific: **dashboard reconciliation could not be confirmed** (requirement #3). Tavily's `/usage` counters remained frozen at `key_usage=17, search_usage=17, extract_usage=0` across six readings spanning ~35 minutes, despite 10 successful, ledger-counted credits of live POSTs in this session. Every spend-side check passed exactly (ledger vs. counted HTTP ground truth). Either the counters update in long batches, or this key's counters do not reflect interactive API spend in near-real time; this test cannot distinguish the two, and the budget is exhausted, so no further spend was made to force the issue. Everything else in scope passed. Details below; recommended follow-ups in §8.

## 1. Method and safety rails

- Disposable scripts in the approved temp dir (`l1_live_smoke.py`, `l1_smoke_part2.py`, `l1_usage_probe.py`); nothing added to the repo except this report.
- Fresh `TavilyCreditLedger` in temp capped at **10 monthly / 10 daily credits** — the cap is enforced by the ledger itself (reserve returns `None` beyond it), so overspend was structurally impossible beyond 10.
- A counting shim wrapped `requests.post` (endpoint + status + elapsed only; payloads/headers never logged) as ground truth for actual HTTP calls.
- API key handled only via the app's existing `settings` object (presence checked as a boolean; value never printed or logged). `.env` was never opened, read, or modified by the test author; runtime overrides (`tavily_enabled=True`) were in-process attributes only and died with the process. `LIVE_RESEARCH_ENABLED` was never enabled anywhere.
- Zero-cost checks ran first, against separate scratch ledgers, before any live call.

## 2. Actual live request counts and credit consumption

Live POSTs (all HTTP 200):

| # | Step | POSTs | Ledger delta | Cumulative ledger |
|---|---|---|---|---|
| 1 | Basic search ×1 | 1 search | +1 | 1 |
| 2 | Advanced search ×1 | 1 search | +2 | 3 |
| 3 | Extract, 3 URLs → 2 successes | 1 extract | +1 = ceil(2/5) | 4 |
| 4 | Concurrent basic ×3 (parallel, 2.52s wall) | 3 search | +3 | 7 |
| 5 | Cache repeat of step 1 | 0 | +0 | 7 |
| 6 | Extract probe, 3 URLs → 3 successes | 1 extract | +1 = ceil(3/5) | 8 |
| 7 | Advanced search probe | 1 search | +2 | 10 (hard cap reached; stop) |

Totals: **search POSTs 6** (basic ×4, advanced ×2), **extract POSTs 2** (5 cumulative successful URLs). Test ledger final: **10/10**. Expected vs. actual ledger consumption matched the billing model at every step (basic=1, advanced=2, extract=ceil(successes/5) per call, cache=0). No step produced a ledger-vs-POST mismatch, so no abort-on-mismatch triggered; spending stopped because the 10-credit budget was exactly exhausted (constraint satisfied, 0 credits of headroom used beyond plan — planned total was 7, probes 6–7 were the pre-declared controlled-delta follow-ups consuming the remaining 3).

## 3. Zero-cost verification results (all PASS)

| Check | Result |
|---|---|
| Quota exhaustion | PASS — limit-2 ledger: `reserve(2)` ok, `reserve(1)` beyond cap → `None`, no post possible |
| Concurrent reservations | PASS — 10 threads × `reserve(1)` vs limit 5 → exactly 5 succeeded, `credits_used=5` |
| Idempotent settlement | PASS — settle#1 `True`, settle#2/settle(0)/release-on-settled `False`, unknown id `False`, counter unchanged |
| Timeout handling (mocked transport) | PASS — mocked `requests.Timeout` (0 credits): search returned `[]`, settled full 1-credit reservation. Live timeouts were deliberately **not** probed: settlement is conservative-by-design (full reservation), and a live probe would manufacture an expected ledger-vs-dashboard delta while burning budget |
| Failure isolation (mocked transport) | PASS — one timing-out query + one good query in one parallel batch: good results returned, bad query isolated, scratch delta = 2 (1 timeout-full + 1 success) |

## 4. Dashboard reconciliation — the failing requirement

Evidence trail:

1. First `/usage` attempt returned **405 twice**. Root cause was a bug in my smoke script, not Tavily: `usage_snapshot` called `requests.post` against the GET-only `/usage` endpoint. Cost: 0 credits. Consequence: no true "before" counters exist for the main run's 7 credits.
2. Correct GET `/usage` (Bearer auth per Tavily docs) works and returns: `key.usage=17, key.search_usage=17, key.extract_usage=0`, plan `Researcher`, `plan_usage=17`, `plan_limit=1000`. `/logs` (per-request credit history) probe → **403 "paying customers only"**, as documented for free plans; no retroactive per-call evidence available on this plan.
3. Six GET readings over ~35 minutes (before main-run follow-ups, after extract probe, after advanced probe, two lag re-checks, final) were **byte-identical: 17 / 17 / 0**. Controlled probes that should have moved counters — extract probe (cumulative successes 2→5; predicted extract 0→1 under cumulative-accumulation semantics) and advanced probe (predicted search +2) — produced **zero delta** at every reading.

Interpretation, stated plainly:

- The counters are either batch-updated on a slow cadence, or they do not reflect this key's interactive spend near-real-time. The initial session-consistent reading (search=17 ≈ prior usage + our 7 search-attributable ledger credits) is **not proof** of reconciliation, because the pre-test baseline was never captured (script bug, §4.1) and later controlled spends did not move the counters at all.
- Because the dashboard read-back was static, **no conclusion can be drawn from counters about extract billing semantics** (per-call ceil vs. cumulative-per-5). Tavily's docs say "every 5 successful URL extractions cost 1 API credit," which reads cumulative; the app ledger's per-call `ceil(successes/5)` is the conservative direction under either semantics (never under-reserves). This remains an open modeling question, not a demonstrated mismatch.
- Advanced=2 and basic=1: confirmed at the HTTP/ledger layer and consistent with Tavily's published pricing, but **not isolated via dashboard delta** (counters static; budget exhausted).

Per the pre-committed criterion (PASS only if delayed counters reconcile), requirement #3 is **unmet → overall FAIL**. Note what did *not* fail: no overspend occurred (ledger cap held at exactly 10), no unexpected charge was observed at the HTTP layer (every POST accounted exactly once), and no step's ledger delta deviated from the modeled billable amount.

## 5. Failures and incidents (complete list)

1. **Dashboard reconciliation unconfirmed** (§4) — the verdict-driving failure.
2. Smoke-script bug: POST sent to GET-only `/usage` (405 ×2, 0 credits, lost the pre-spend baseline). Mine, in disposable test code only; app code unaffected.
3. No other failures. No 4xx/429/5xx responses, no timeouts, no retries observed (counting shim showed exactly one POST per budgeted call in every live step).

## 6. Compliance confirmations

- Total live spend: **10 credits** (test-ledger cap), all counted POSTs HTTP 200. Budget exhausted → stopped immediately, no further calls.
- No `.env` read/modified (key presence via app `settings` only, never exposed); no production configuration changed; `LIVE_RESEARCH_ENABLED` remains default-off; no migrations; no seed import; L2 not started.
- Repo untouched by the test: `data\tavily_credit_usage.json` SHA-256 `2EF40A7CC6C832422A39B23AE414A57DF650AF5D29E7306E28BB676F44D88A56` and mtime identical before/after; `git status --porcelain` count 33 before and after (pre-existing uncommitted work preserved). No commit, no push.
- Full app test suite remains 465 passed (L1 implementation, previous segment; unchanged by this smoke test).

## 7. What was verified vs. not verified

Verified live: basic=1, advanced=2, extract settlements at ceil(successes/5) per call in the ledger, concurrent parallel spend accounting under cap, cache=0, exact-once POST discipline, hard-cap enforcement without overspend. Verified (mocked transport, real ledger code): quota exhaustion, concurrent-reservation atomicity, idempotent settlement, timeout settlement, per-query failure isolation.

Not verified: dashboard counter movement / per-call dashboard credits (static counters; `/logs` paywalled on Researcher), extract cumulative-vs-ceil semantics at Tavily's billing layer, live timeout settlement against actual charges, multi-process ledger behavior (single-process assumption, documented in L1).

## 8. Recommended follow-ups (need separate approval)

1. **Read-back retry, zero spend:** re-read `/usage` after several hours / next day. If counters then show search=19+ and extract≥1, the batch-lag explanation is confirmed retroactively and requirement #3 can be re-scored PASS-with-latency-note. If still static, investigate key type (development vs. production key semantics) with Tavily support/docs.
2. **Fix the smoke script's usage call** (GET, and capture baseline before any spend) before any future live test; budget a baseline+after pair.
3. **Extract modeling:** if Tavily confirms cumulative-per-5 billing, consider relaxing the ledger's per-call ceil to cumulative tracking (saves ≤1 credit per small batch) — optional optimization; current behavior is safe-side.
4. Do not enable `live_research_enabled` by default on the basis of this test; the ledger/HTTP layer is proven, the dashboard read-back path is not.

## 9. Addendum — 2026-12-11 zero-cost `/usage` re-check

Zero-cost read-back only (GET `/usage` via `l1_usage_probe.py`; no search/extract calls, no credits spent, no `.env`/config change, no commit/push):

| Counter | Frozen reading (2026-12-10) | Re-check (2026-12-11) | Delta |
|---|---:|---:|---:|
| `key_usage` | 17 | 26 | +9 |
| `key_search_usage` | 17 | 25 | +8 |
| `key_extract_usage` | 0 | 1 | +1 |
| `account_plan_usage` | 17 | 26 | +9 |

`/logs` still returns 403 (paying customers only).

**Batch-lag confirmed.** Both predictions matched: search moved past 19 (to 25, +8 = 4 basic ×1 + 2 advanced ×2 from the smoke test) and extract reached 1 (5 cumulative successful URLs billed as `ceil(5/5)=1` at Tavily's billing layer, vs. the app ledger's per-call `ceil(successes/5)` which settled 1+1=2 — the dashboard's cumulative model is confirmed safe-side for the app ledger). Combined delta (+9) reconciles with the smoke test's 10-credit test-ledger spend within the 1-credit cumulative-extract difference. Requirement #3 (dashboard reconciliation) can be re-scored PASS-with-batch-latency-note: counters were static during the test window and updated by the next-day read-back. No further action taken; stopping here awaiting approval.
