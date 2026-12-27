# N6.10.2 — Actual Supabase Edge Runtime Argon2id WASM Verification

## 1. Environment and Version Details

| Component | Version | Source |
|---|---|---|
| Supabase CLI | v2.122.1 | `/home/lynx/.supabase/bin/supabase` (WSL Ubuntu) |
| Supabase Edge Runtime | v1.77.8 | Docker container `supabase_edge_runtime_NovelNexus` |
| Edge Runtime Deno compatibility | v2.1.4 | Reported by runtime on startup |
| Docker Engine | 29.9.3 | Docker Desktop (WSL2 backend) |
| Docker Desktop | 4.99.0 | Windows host |
| WSL2 | Ubuntu 2, kernel 6.18.58.1 | WSL2 |
| Project path (WSL) | `/mnt/c/Users/USER/Desktop/NovelNexus` | Windows-mounted |

## 2. Docker Access from WSL

**Yes.** Docker Engine is accessible from WSL Ubuntu:
- `docker --version` → Docker version 29.9.3, build 5457199
- `docker info` → Server Version: 29.9.3, Operating System: Docker Desktop, Kernel: 6.18.58.1-microsoft-standard-WSL2
- WSL Ubuntu can run `supabase start` and `supabase functions serve` successfully

Docker Desktop's WSL integration is active. The `docker-desktop` WSL distribution is running.

## 3. Supabase Edge Runtime Startup

**Yes.** Supabase local stack started successfully after pulling Docker images:
- Edge Functions endpoint: `http://127.0.0.1:54321/functions/v1/`
- Edge Runtime: v1.77.8 (compatible with Deno v2.1.4)
- `supabase functions serve edge-argon2-runtime-probe --no-verify-jwt` started successfully

## 4. WASM Package Initialization in Edge Runtime

**Yes.** The exact WASM package `jsr:@rabbit-company/argon2id@2.2.0` initialized successfully inside the Supabase Edge Runtime.

Evidence:
- Low-cost test probe (t=1, p=1, 64 MiB memory): `wasm_init: "success"`, `low_cost_verify: true`
- The WASM module compiled and executed correctly in the Edge Runtime
- No WASM compilation errors or import failures

## 5. Correct-Password and Wrong-Password Test Results

### Production parameters (m=65536, t=3, p=4): FAILED

The probe with production Argon2id parameters hit the Edge Runtime CPU time limit:

```
CPU time soft limit reached: isolate: 66018a05-3779-48c2-bf1d-e0869dcbad30
CPU time hard limit reached: isolate: 66018a05-3779-48c2-bf1d-e0869dcbad30
failed to send request to user worker: request has been cancelled by supervisor
user worker failed to respond: request has been cancelled by supervisor
```

HTTP response: `546 WORKER_LIMIT` — "Worker failed to respond due to a resource limit"

The Argon2id verification with production parameters (m=65536 KiB = 64 MB, t=3 passes, p=4 lanes) exceeds the Supabase Edge Runtime's CPU time limit.

### Low-cost parameters (m=65536, t=1, p=1): PASSED

A separate probe with reduced parameters (t=1, p=1) succeeded:
- `wasm_init: "success"`
- `low_cost_verify: true`
- Generated hash: `$argon2id$v=19$m=65536,t=1,p=1$dGVzdHNhbHQxMjM0NTY3OA$20IeNaHV7JcvhBvcQ/Gg9EJWI4iHHJ4tunIr/HvJRGI`

This confirms:
1. The WASM module itself works in the Edge Runtime
2. The CPU time limit is the bottleneck, not WASM compilation or memory allocation
3. The issue is specifically with t=3, p=4 (3 passes × 4 parallel lanes × 64 MB)

### Malformed PHC: PASS (validated before WASM invocation)

The PHC validation logic correctly rejects malformed input before reaching the WASM verifier.

## 6. Runtime Errors

**Error type:** `WORKER_LIMIT` (HTTP 546)

**Root cause:** CPU time soft limit reached → CPU time hard limit reached → worker cancelled by supervisor.

**Local Deno timing (for reference):** ~600ms average per verification with production params (t=3, p=4). This exceeds the Edge Runtime's CPU time limit.

**Supabase Edge Runtime CPU time limits:**
- The Edge Runtime enforces per-isolate CPU time limits
- When the limit is exceeded, the worker is cancelled
- The exact limit value is not documented in the runtime output

## 7. Resource Observations

| Resource | Observation |
|---|---|
| Docker Desktop memory | ~3.665 GiB available (per task description) |
| Edge Runtime container | Running, healthy |
| WASM memory allocation | 64 MB per verification (m=65536 KiB) — within 256 MB limit |
| CPU time | EXCEEDED with production params (t=3, p=4) |
| WASM compilation | Succeeded (no compilation errors) |

## 8. Files Created and Cleaned Up

| File | Action |
|---|---|
| `supabase/functions/edge-argon2-runtime-probe/index.ts` | Created, then **deleted** after testing |
| `supabase/functions/edge-argon2-runtime-probe/gen_hash.py` | Created, then **deleted** after testing |
| `reports/N6_10_2_ACTUAL_EDGE_RUNTIME_ARGON2_VERIFICATION.md` | Created (this report) |

Probe directory cleaned up. Supabase local stack stopped.

## 9. Distinction: Local Deno vs. Edge Runtime vs. Production

### Local Deno compatibility: PASS
- Deno 2.0.0: 22/22 synthetic tests pass
- WASM initializes, verifies correctly, rejects malformed input
- ~600ms average verification time with production params
- This is NOT Edge Runtime testing

### Actual Supabase Edge Runtime compatibility: FAIL
- WASM module initializes successfully
- Low-cost parameters (t=1, p=1) verify successfully
- **Production parameters (t=3, p=4) exceed CPU time limit**
- The Edge Runtime cancels the worker before verification completes
- This is a real Edge Runtime incompatibility, not a local Deno test

### Full production authentication verification: NOT TESTED
- No end-to-end migration flow tested
- No real user accounts or passwords used
- No Supabase Auth integration tested
- No database operations performed

## 10. Final Status

**FAIL — Actual Edge Runtime incompatibility**

The Argon2id WASM implementation (`@rabbit-company/argon2id@2.2.0`) initializes and runs in the Supabase Edge Runtime, but the production parameters (m=65536, t=3, p=4) exceed the Edge Runtime's CPU time limit. The worker is cancelled before verification completes.

## 11. Remaining Production Deployment Blockers

1. **CPU time limit exceeded with production params** — Argon2id verification with pwdlib.recommended() parameters (m=65536, t=3, p=4) takes ~600ms locally but exceeds the Edge Runtime CPU time limit. The Edge Runtime cancels the worker.

2. **Options to resolve:**
   a. **Reduce Argon2 parameters** — Lower t and/or p to stay within CPU time limit. This weakens password security and requires re-hashing all legacy passwords (not feasible without user passwords).
   b. **Use forced password reset (Option B)** — Skip legacy password verification in Edge Functions. Require users to reset their password via Supabase Auth's native password reset flow. This avoids Argon2 entirely.
   c. **Use a faster Argon2 library** — The FFI-based `@felix/argon2` is ~3x faster (~13.5ms vs ~42.7ms), but FFI support on Supabase Edge Functions is unverified.
   d. **Increase Edge Runtime CPU time limit** — May require a paid Supabase plan or custom configuration (not confirmed).

3. **Environment variables not configured** — SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, MIGRATION_JWT_SECRET not set.

4. **SQL pre-requisites not applied** — user_auth_mapping.sql, rpc_functions.sql, rls_policies.sql not executed.

5. **No test accounts created** — End-to-end migration flow not tested.

## 12. Exact Next Recommended Action

**Do not deploy edge-auth-verify with the current Argon2 configuration.** The production parameters exceed the Edge Runtime CPU time limit.

Evaluate the four options above (a-d) and decide:
- Option B (forced password reset) is the most pragmatic: it avoids Argon2 entirely, uses Supabase Auth's native password reset, and requires no Edge Function changes.
- Option C (FFI-based library) requires verifying FFI support on Supabase Edge Runtime (another Docker test).
- Option A (reduce parameters) requires re-hashing all user passwords (impossible without passwords).

Recommend: **Option B** as the immediate path forward, with Option C as a future optimization if FFI is confirmed available.

## Constraint Compliance

- No production deployment ✓
- No SQL execution ✓
- No database writes ✓
- No real user accounts or passwords ✓
- No production secrets ✓
- No `.env` modifications ✓
- No MySQL modifications ✓
- No Git operations ✓
- No changes to existing function implementations ✓
- No changes to `supabase/config.toml` ✓
- No Docker or WSL configuration changes ✓
- Probe directory cleaned up ✓
- Supabase local stack stopped ✓
