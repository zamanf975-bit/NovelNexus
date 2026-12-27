# Phase L1 — Live Research Engine Implementation Report

Date: 2026-12-10
Governing audit: `reports/LIVE_RESEARCH_ENGINE_ARCHITECTURE_AUDIT.md` (decisions D1–D8)
Status: implemented behind feature flags, **disabled by default**, verified with mocked tests only. No live external calls were made. Stopping here for approval; L2 not started.

## 1. Summary

L1 adds an opt-in deterministic live-research path to recommendation search:

parse → plan queries → (catalog ‖ Open Library ‖ Tavily) in parallel → normalize/dedupe → hard-constraint filter → evidence scoring → templated explanations, with an optional single LLM rerank behind a separate flag.

Tavily billing was corrected to actual billable credits with atomic reservations and idempotent settlement in a new fail-closed ledger. CrewAI code is preserved untouched behind its existing path (D1). Everything live is gated by `live_research_enabled` / `tavily_enabled`, both off by default (D2). No Exa (D3), no seed import (D7), no Supabase/pgvector (D6), no migrations, no `.env` changes.

## 2. Changed files (L1 only)

The working tree also contains pre-existing uncommitted work from earlier phases (Phase 1/2A/2B-1/Tavily integration). The files below are the L1 delta:

| File | Change |
|---|---|
| `backend/services/tavily_ledger.py` | **New.** `TavilyCreditLedger`: thread-safe, file-backed, fail-closed credit ledger with reserve/settle/release, month + day caps, idempotent re-reserve and settlement, corrupt-file fail-closed. Separate from the Royal Road `CreditLedger` (whose persisted format `tests/test_royalroad_credit_ledger.py` pins to exactly `{"month", "credits_used"}`). |
| `backend/services/research_orchestrator.py` | **New.** `run_live_research(...)` deterministic orchestrator; optional `_llm_rerank()` (max 1 call, Groq → OpenRouter fallback, ID-validated, failure returns original order). |
| `backend/services/web_discovery_service.py` | Tavily accounting rework (see §3), parallel search/extract/fetches with deadline checks, ledger-backed `_tavily_urls()`, `_get_tavily_ledger()`, `_reset_tavily_ledger_for_tests()`. |
| `backend/services/agentic_discovery_service.py` | `_build_tavily_queries()` now iterates **all** configured domains (royalroad.com, novelupdates.com, novelfire.com, scribblehub.com, wattpad.com; cap 6) and never puts avoided-content terms into positive queries. `_build_tavily_candidate()` confidence gate (see §5). Both `_TavilyBudget` call sites now pass the shared ledger. Removed the stale unconditional `partially_verified` boost that ran after the confidence gate. |
| `backend/services/semantic_recommendation_service.py` | `search_recommendations()` delegates to `run_live_research` only when `settings.live_research_enabled` and only accepts a non-empty result; exceptions log and fall through to the unchanged deterministic path. |
| `backend/schemas/recommendation.py` | Additive only: `evidence_confidence` (`high|medium|low|unknown`) and `relevance_score` (0–100) on `RecommendationResponse`; `mode` gains `"live_research"`; `research_status` (`complete|partial|degraded`) on `RecommendationSearchResponse`. All default `None` — flag-off responses are byte-compatible in shape. |
| `backend/core/config.py` | New settings with safe defaults (§7). |
| `.env.example` | Documents the new variables; no secrets; real `.env` untouched. |
| `tests/test_live_research_l1.py` | **New.** 31 tests (§6). |

Untouched by L1: CrewAI agent code paths, `backend/services/credit_ledger.py`, database models/migrations, frontend, `data/catalog_seed_50.*`, all prior reports/benchmarks.

## 3. Tavily accounting (actual billable credits)

Old model charged 1 credit per HTTP request regardless of depth and counted extracts per URL — both wrong vs. Tavily billing. New model:

- **Search:** basic depth = 1 credit/request, advanced = 2 credits/request.
- **Extract:** `ceil(successful_urls / 5)` credits (1 per 5 successful URLs).
- **Reservation:** before any request, the full worst-case amount is reserved atomically in `TavilyCreditLedger` (month + day caps enforced at reserve time). Concurrent requests cannot overspend: reservation + spend are serialized under one lock, and persisted state is written at settle/release.
- **Settlement:** idempotent (`settle` with the same reservation ID is a no-op after the first). Success settles the actual billable amount; HTTP 4xx/rejected settles 0 (not billable); timeout/transport settles the full reservation (the request may have been processed upstream). Extract timeouts settle the reserved worst case.
- **Cache hits:** 0 credits (checked before reserving).

Worked examples (covered by tests):

| Scenario | Reserved | Settled |
|---|---|---|
| 1 basic search, HTTP 200 | 1 | 1 |
| 1 advanced search, HTTP 200 | 2 | 2 |
| 1 basic search, HTTP 429 | 1 | 0 |
| Basic search exceeding daily cap | — | no request sent |
| Extract 8 successful URLs | 2 | 2 |
| Extract 3 or 6 successful URLs | 2 (worst case for batch) | 1 |
| Cached search repeat | 0 | 0 |

## 4. Concurrency, timeouts, deadlines

- Tavily searches for distinct queries run in a `ThreadPoolExecutor` bounded by `live_research_max_concurrency` (default 4); per-query failures are isolated (one bad query never fails the batch).
- Tavily extracts are split into atomic slots against the remaining budget; results truncate to the allowance instead of overrunning.
- `web_search_many(..., deadline=...)`: page fetches run in parallel (bounded); **no fetch starts after the deadline** — the check happens both at submit time and at fetch start inside the worker (queued tasks re-check, which a test pins down: with concurrency 1 and a 0.35s deadline, later queued fetches never start).
- Orchestrator: catalog leg runs on the calling thread; Open Library (`search_openlibrary_many`) and Tavily legs run in parallel threads; soft deadline 25s / hard deadline 45s defaults (D8). At the hard cap it returns partial results with `research_status="partial"` (or `"degraded"` if no leg produced usable evidence) instead of hanging.
- Per-source timeouts unchanged (`web_discovery_timeout_seconds`).

Known accepted concern: per-domain `_LAST_FETCH` throttle state in `web_discovery_service._fetch` is mutated from worker threads; correctness relies mainly on the GIL for simple attribute assignment. Flagged for a future hardening pass if profiling shows contention.

## 5. Query generation and confidence rules

**Queries** (`_build_tavily_queries`): all relevant domains are covered (previously only a subset, and avoided terms like "avoid cultivation" were being sent as positive search text, which biases results *toward* the excluded content). `content_to_avoid` terms are now used only in the downstream hard-constraint post-filter, never in search text.

**Confidence** (`_build_tavily_candidate`): regex-extracted fields (author pattern, premise paragraph, publication status) are low-confidence heuristics and **never** raise confidence by themselves. `partially_verified`/`medium` requires all three:
1. normalized extracted-page title == normalized search-result title,
2. an author was extracted,
3. premise ≥ 80 chars.

Unknowns stay unknown (no invented protagonist/power/status). The pre-existing unconditional boost after this block (any extract ⇒ `partially_verified`) was removed — it silently defeated the gate; a regression test now pins title-mismatch ⇒ `unverified/low`.

## 6. Tests

`tests/test_live_research_l1.py` — 31 tests, all mocked (no network):

- Ledger: exact reserve/settle arithmetic (basic=1, advanced=2, extract batches), idempotent re-reserve and double-settle, concurrency (parallel reservations never exceed cap), persistence round-trip, month/day rollover, fail-closed on corrupt file.
- Tavily search: basic/advanced billing, HTTP 429 settles 0, timeout settles full reservation, cache hit settles 0, daily-cap blocks before any POST, parallel queries complete in < 0.75s for 3×0.25s sleeps, per-query failure isolation.
- Tavily extract: 8 successes → 2 credits, 3/6 successes → 1, zero allowance blocks the call.
- `web_search_many`: parallel fetch wall-time, deadline stops queued fetches from starting.
- Query generation: all five domains present, no excluded terms in positive queries.
- Confidence: title mismatch + extract stays `unverified`; title agreement + author + long premise becomes `partially_verified/medium`.
- End-to-end (mocked Tavily + Open Library through the API): flag on returns `mode="live_research"` with the mocked candidate, ledger settles at exactly 4 credits for the scripted call pattern, hard-exclusion filters a cultivation candidate even when Tavily returns it; flag off asserts `deterministic_fallback`, `research_status is None`, and **zero** Tavily POSTs; LLM rerank disabled by default.

Results:

```
tests/test_live_research_l1.py tests/test_tavily_deep_research.py tests/test_web_discovery.py
68 passed

Full suite: 465 passed (434 baseline + 31 new), 0 failed
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp=C:\Users\USER\AppData\Local\Temp\kilo\pytest-bt3
```

Commands were run with `$env:PYTHONIOENCODING='utf-8'` and an explicit `--basetemp` under the approved temp dir (Windows `tmp_path` permission workaround used in prior phases).

## 7. Feature-flag configuration (all off by default)

In `backend/core/config.py`, documented in `.env.example`:

| Setting | Env var | Default |
|---|---|---|
| `tavily_monthly_credit_limit` | `TAVILY_MONTHLY_CREDIT_LIMIT` | 1000 |
| `tavily_daily_credit_limit` | `TAVILY_DAILY_CREDIT_LIMIT` | 150 |
| `tavily_credit_ledger_path` | `TAVILY_CREDIT_LEDGER_PATH` | `data/tavily_credit_usage.json` |
| `live_research_enabled` | `LIVE_RESEARCH_ENABLED` | `false` |
| `live_research_llm_enabled` | `LIVE_RESEARCH_LLM_ENABLED` | `false` |
| `live_research_soft_deadline_seconds` | `LIVE_RESEARCH_SOFT_DEADLINE_SECONDS` | 25 |
| `live_research_hard_deadline_seconds` | `LIVE_RESEARCH_HARD_DEADLINE_SECONDS` | 45 |
| `live_research_max_concurrency` | `LIVE_RESEARCH_MAX_CONCURRENCY` | 4 |
| `openrouter_api_key` | `OPENROUTER_API_KEY` | empty |
| `openrouter_model` | `OPENROUTER_MODEL` | `openrouter/free` |

Response contract additions: `mode="live_research"`, `research_status` (`complete|partial|degraded`), per-item `evidence_confidence` and `relevance_score`. With flags off, responses are exactly as before (`mode="deterministic_fallback"`, `research_status=null`).

## 8. Known limitations / unverified

- **No live verification yet** (by design, D2): real Tavily/OpenRouter/Groq behavior, billing settlement against actual invoices, and latency under production load are untested. The next step requires a separately approved, capped live smoke test.
- Optional LLM rerank has **no token/cost ledger** (deferred); it is capped at 1 call/request, disabled by default, and any failure returns the deterministic order. ID validation prevents hallucinated candidate injection.
- `TavilyCreditLedger` is single-process file-backed (same assumption class as the existing Royal Road ledger). Multi-worker deployments would need a shared store; reserve/settle is atomic within the process only.
- `_LAST_FETCH` per-domain throttle mutated from worker threads (GIL-reliant; noted in §4).
- Orchestrator Tavily leg uses the first 3 planned queries, basic depth, top-5 extracts — conservative v1 bounds, tunable via settings later.
- Discovered candidates are returned as ephemeral `ExternalCandidate`s; nothing is persisted (staging persistence is D5 territory, not built in L1).

## 9. Compliance confirmations

- No live Tavily/OpenRouter/Groq calls; no credits consumed; all tests mocked.
- No `.env` read or modified; no credentials touched; `.gitignore` unchanged.
- No schema changes, no migrations, no DB writes/imports (seed import remains L2, D7).
- No Exa, no Supabase/pgvector, no frontend changes, no dependency installs.
- CrewAI code preserved; the new path is additive and flag-gated.
- No commit, no push. Pre-existing uncommitted work from earlier phases left as-is.
- `git diff --check` clean on all L1-touched tracked files (CRLF warnings only).

## 10. Recommendation

Approve L1 as-is, then (separately) approve a capped live verification: enable `tavily_enabled` + `live_research_enabled` in a non-production environment with the daily/monthly caps above, run a small fixed prompt set, and reconcile settled ledger credits against the Tavily dashboard before considering any default-on rollout or the L2 seed import.
