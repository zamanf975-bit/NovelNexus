# N6.8 — Edge Function Deployment Readiness Report

## Objective
Prepare the authentication Edge Functions for a controlled first deployment.
Nothing was deployed.

## 1. Exact Issues Found and Corrected

**Issue 1 — No `supabase/config.toml` exists.** (Finding, not corrected — deployment blocker)
- Supabase Edge Function gateway configuration (JWT verification, CORS rules,
  function triggers) has no config file. Default behavior applies.
- Impact: Cannot confirm per-function JWT verification settings at the gateway level.

**Issue 2 — `edge-complete-migration` returns raw `updateError.message`.** (Finding)
- `supabase/functions/edge-complete-migration/index.ts:172`:
  `return new Response(JSON.stringify({ error: updateError.message }), ...)`
  could expose internal Supabase Admin API error details.
- Fix: Replace with generic `"Failed to set password"` message.

**Issue 3 — `edge-auth-verify` uses `supabase.auth.admin.listUsers()` (O(n) scan).** (Finding)
- `supabase/functions/edge-auth-verify/index.ts:215`: Lists ALL users to find one
  by email. Performance degrades linearly with user count.
- Impact: Not a security issue, but a scalability concern. Acceptable for initial
  deployment; optimize later.

**Issue 4 — `edge-map-google-user` sends `access_token` in request body.** (Finding, minor)
- `supabase/functions/edge-map-google-user/index.ts:83`: Token passed in JSON body
  rather than `Authorization: Bearer` header. Functionally works but less conventional.

No code changes were made during N6.8 — this was an inspection/readiness review only.

## 2. Files Changed

None. No files were modified during N6.8.

## 3. Function Configuration Findings

| Function | Imports | Pinned Deps | FFI? | WASM? | Env Vars Documented | Service-Role Safe? | JWT Auth Needed? |
|---|---|---|---|---|---|---|---|
| `edge-auth-verify` | `@rabbit-company/argon2id@2.2.0`, `@supabase/supabase-js@2`, `std@0.208.0` | Yes (exact version) | No | Yes | SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, MIGRATION_JWT_SECRET | Yes | No (public verify endpoint) |
| `edge-complete-migration` | `@supabase/supabase-js@2`, `std@0.208.0` | Yes | N/A | N/A | SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, MIGRATION_JWT_SECRET | Yes | No (token-based auth) |
| `edge-map-google-user` | `@supabase/supabase-js@2`, `std@0.208.0` | Yes | N/A | N/A | SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY | Yes | Yes (access_token verified via `auth.getUser`) |
| `edge-google-oauth-callback` | None (stub) | N/A | N/A | N/A | GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET (Supabase dashboard) | N/A | N/A (superseded by native provider) |

**No FFI dependency remains** — `@rabbit-company/argon2id@2.2.0` is pure WASM (confirmed in N6.6/N6.7).

**WASM dependency resolves correctly** — confirmed via Deno 2.0.0 test run in N6.7 (22/22 tests pass).

**CORS:** All functions set `Access-Control-Allow-Origin: "*"`. Appropriate for public verify endpoint; acceptable for auth-token-protected endpoints since they validate credentials server-side.

**Error handling:** All functions return generic messages (`"Invalid credentials"`, `"Internal error"`). No hashes, tokens, passwords, or stack traces exposed. Exception: `edge-complete-migration` line 172 returns `updateError.message` (Issue 2).

## 4. Deployment Checklist

### Required Supabase Edge Function Secrets (set in Supabase dashboard → Edge Functions → Settings)
```
SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY
MIGRATION_JWT_SECRET
```
Never commit these to version control. Never prefix with `NEXT_PUBLIC_`.

### Required Google OAuth Dashboard Settings (Supabase dashboard → Authentication → Providers → Google)
- Provider: Google (native Supabase Auth, not custom Edge Function)
- Client ID: From Google Cloud Console
- Client Secret: From Google Cloud Console
- Redirect URL: `https://<project-ref>.supabase.co/auth/v1/callback`
- Enabled: Yes

`edge-google-oauth-callback` is superseded — do NOT deploy it.

### Function Deployment Order
1. `edge-auth-verify` — legacy password verification entry point
2. `edge-complete-migration` — token consumption + password set
3. `edge-map-google-user` — Google account linking
4. Do NOT deploy `edge-google-oauth-callback` (superseded)

### SQL Pre-requisites (apply before deploying functions)
Apply in this order via Supabase SQL Editor:
1. `supabase/sql/user_auth_mapping.sql` — mapping table + RLS
2. `supabase/sql/rpc_functions.sql` — `fn_consume_migration_token` + other RPCs
3. `supabase/sql/rls_policies.sql` — RLS policies on all tables

`fn_consume_migration_token` is SECURITY DEFINER with EXECUTE revoked from PUBLIC/anon/authenticated — only service-role (Edge Functions) can call it.

### Synthetic Test Account Procedure
1. Create a test legacy user in MySQL with a known password (not production data)
2. Migrate the user to PostgreSQL via `scripts/migrate_mysql_to_postgres.py` (dry-run or execute)
3. Call `edge-auth-verify` with test email + correct password → expect `migration_token`
4. Call `edge-auth-verify` with test email + wrong password → expect 401
5. Call `edge-complete-migration` with valid token + new password → expect `success: true`
6. Call `edge-complete-migration` with same token again → expect 401 (JTI consumed)
7. Call `edge-complete-migration` with expired token → expect 401

### Rollback Procedure
1. Remove Edge Function secrets from Supabase dashboard → functions become non-operational
2. Do NOT drop `user_auth_mapping` table or RPC functions (data loss)
3. To re-enable: restore secrets, redeploy functions
4. If SQL was applied incorrectly: drop and recreate `user_auth_mapping` (empty table, no data loss)

## 5. Migration-Flow Correctness Verification

| Property | Status | Evidence |
|---|---|---|
| Legacy password account cannot be linked via Google email match alone | PASS | `edge-map-google-user:142-151`: `auth_provider === "password"` returns 409, refuses auto-link |
| Google account requires verified provider identity | PASS | `edge-map-google-user:106-112`: extracts `googleSub` from `authUser.identities[]` (server-verified), not client-editable `user_metadata` |
| Existing mapped accounts cannot receive duplicate mappings | PASS | `edge-map-google-user:177-193`: checks existing mapping before insert; `edge-auth-verify:291-299`: returns `already_migrated` if mapping exists |
| JTI is single-use | PASS | `fn_consume_migration_token` (`rpc_functions.sql:332-339`): atomic `UPDATE ... RETURNING` clears JTI; unique partial index on `migration_jti` (`user_auth_mapping.sql:38-40`) |
| Migration tokens expire | PASS | `edge-auth-verify:63`: 15-minute TTL; `edge-complete-migration:109-111`: checks `payload.exp`; RPC checks `migration_expires_at > now()` |
| Password hashes never returned to frontend | PASS | `edge-auth-verify:348-355`: response returns only `id, email, username` — `hashed_password` selected but never included in response |
| Failed password update has safe recovery path | PASS | `edge-complete-migration:169-171`: JTI consumed but user can re-verify via `edge-auth-verify` for a new token |

## 6. Remaining Blockers

1. **No `supabase/config.toml`** — Edge Function gateway settings (JWT verification, CORS) undefined. Must be created before deployment to confirm per-function auth requirements.
2. **No live Supabase Edge Runtime testing** — Deno 2.0.0 local tests (N6.7) are not identical to Supabase Edge Runtime. WASM compilation and memory behavior may differ.
3. **Environment variables not configured** — `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `MIGRATION_JWT_SECRET` not yet set in Supabase dashboard.
4. **Pre-deployment code fixes needed** — Issue 2 (`updateError.message` exposure) should be corrected before deployment.
5. **No test accounts created** — End-to-end migration flow not tested with real records.

## 7. Constraint Compliance

- No SQL execution ✓
- No function deployment ✓
- No secrets changes ✓
- No production account modifications ✓
- No `.env` changes ✓
- No MySQL or PostgreSQL data changes ✓
- No Git commit/push ✓
- No paid services ✓
- No unrelated audit ✓

**Do not deploy automatically.** Review the pre-deployment code fix (Issue 2) and create `supabase/config.toml` before proceeding with deployment.
