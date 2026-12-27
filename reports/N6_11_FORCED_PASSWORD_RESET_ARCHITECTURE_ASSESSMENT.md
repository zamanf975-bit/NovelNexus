# N6.11 — Forced Password Reset Architecture Assessment

## 1. Existing Architecture Summary

### Authentication Stack
- **Backend:** FastAPI (Python) with JWT tokens (`python-jose`, `pwdlib`/`argon2-cffi`)
- **Legacy users table:** `users` (integer PK, username, email, hashed_password, google_sub, auth_provider, is_active)
- **Password hashing:** Argon2id via `pwdlib.PasswordHash.recommended()` (m=65536, t=3, p=4)
- **Google OAuth:** Backend Authorization Code flow (`GET /auth/google/authorize` → Google → `/auth/google/session` → one-time code exchange)
- **Frontend:** Next.js with localStorage JWT token (`novelnexus.access_token`), FastAPI API calls
- **Supabase migration:** `user_auth_mapping` table links legacy integer IDs to Supabase Auth UUIDs; RLS policies resolve `auth.uid()` to legacy ID via mapping

### Supabase Migration Architecture (Already Built)
- **Edge Functions:** `edge-auth-verify` (legacy Argon2 password verification), `edge-complete-migration` (token consumption + password set), `edge-map-google-user` (Google account linking)
- **SQL:** `user_auth_mapping.sql` (mapping table + RLS), `rpc_functions.sql` (RPC functions including `fn_consume_migration_token`), `rls_policies.sql` (RLS on all tables)
- **Frontend Supabase client:** `frontend-next/src/lib/supabase.ts` (browser client using `@supabase/ssr`)

### Key Constraint (N6.10.2)
Argon2id verification with production parameters (m=65536, t=3, p=4) exceeds the Supabase Edge Runtime CPU time limit. The WASM module initializes and runs, but the worker is cancelled before verification completes.

## 2. Option B Feasibility Assessment

### How Native Password Reset Would Work

**Step 1: Pre-create Supabase Auth users for legacy users**
- For each legacy user in the `users` table, create a corresponding `auth.users` row via Supabase Admin API
- Set `email_confirm: false` (user must verify email during recovery)
- Set a random/unusable password (or no password — Supabase Auth requires a password hash)
- The Supabase Auth user's UUID becomes the `supabase_auth_user_id` in `user_auth_mapping`

**Step 2: User initiates password recovery**
- Frontend calls `supabase.auth.resetPasswordForEmail(email)`
- Supabase Auth sends a recovery email to the user's email address
- The email contains a link with a recovery token

**Step 3: User sets new password**
- User clicks the link, which redirects to the app with a recovery token
- Frontend detects the `PASSWORD_RECOVERY` auth event
- Frontend calls `supabase.auth.updateUser({ password: newPassword })`
- Supabase Auth updates the password and confirms the email

**Step 4: Session established**
- Supabase Auth issues a session (access token + refresh token)
- Frontend stores the session via `@supabase/ssr`
- RLS policies resolve `auth.uid()` to the legacy integer ID via `user_auth_mapping`

### Answers to Assessment Questions

**1. Can existing users initiate password recovery using their existing email?**
Yes. Supabase Auth's `resetPasswordForEmail(email)` sends a recovery email to the specified address. The user must have access to that email. If the email exists in `auth.users`, a recovery email is sent. If not, Supabase Auth silently succeeds (no error returned) to prevent account enumeration.

**2. How should Supabase Auth users be created or recovered?**
Supabase Auth users must be **pre-created** for all legacy users before they can use password recovery. `resetPasswordForEmail()` does NOT create new auth.users rows. Pre-creation requires:
- Iterating all legacy users in the `users` table
- Calling `supabase.auth.admin.createUser({ email, email_confirm: false })` for each
- Recording the resulting UUID in `user_auth_mapping`
- This can be done via a one-time migration script using the Supabase Admin API (service-role key)

**3. How should users establish their new password?**
Via Supabase Auth's native recovery flow:
- `supabase.auth.resetPasswordForEmail(email)` → recovery email sent
- User clicks link → app receives `PASSWORD_RECOVERY` event
- `supabase.auth.updateUser({ password: newPassword })` → password set, email confirmed
- Session established automatically

**4. How can the legacy integer user ID be securely associated with the Supabase Auth UUID?**
The existing `user_auth_mapping` table already supports this:
- `legacy_user_id` (integer, unique, FK to users.id)
- `supabase_auth_user_id` (UUID, unique, FK to auth.users.id)
- RLS policies resolve `auth.uid()` to `legacy_user_id` via this mapping
- Pre-creating auth.users and populating the mapping table links them securely

**5. How should users without access to their original email be handled?**
This is a limitation of Option B. Users who cannot access their original email cannot recover via password reset. Options:
- Admin-assisted email change (requires manual verification, out of scope for automated flow)
- Account recovery via alternative verification (not available in Supabase Auth natively)
- These users would need a support process or would be unable to migrate

**6. What happens to existing Google OAuth users?**
Google users are unaffected by Option B. They:
- Already have `auth_provider = "google"` in the legacy system
- Sign in via Supabase Auth's native Google provider (`supabase.auth.signInWithOAuth({ provider: 'google' })`)
- Are linked to legacy accounts via `edge-map-google-user` (verifies Google sub, prevents auto-link on email match)
- No password reset needed — they authenticate via Google

**7. Can the existing `edge-auth-verify` and `edge-complete-migration` functions be retired?**
Yes. With Option B:
- `edge-auth-verify` (legacy Argon2 password verification) is no longer needed — no legacy password verification occurs
- `edge-complete-migration` (migration token consumption + password set) is no longer needed — Supabase Auth handles password setting natively
- `edge-map-google-user` is STILL needed — Google account linking remains required
- `edge-google-oauth-callback` remains superseded (not deployed)

**8. What changes would be needed in frontend login, registration, and recovery flows?**
Significant frontend changes:
- **Login:** Replace FastAPI `/auth/login` with `supabase.auth.signInWithPassword({ email, password })`
- **Registration:** Replace FastAPI `/auth/register` with `supabase.auth.signUp({ email, password })` + create legacy user record
- **Google OAuth:** Replace backend Authorization Code flow with `supabase.auth.signInWithOAuth({ provider: 'google' })`
- **Password recovery:** Add "Forgot Password" link → `supabase.auth.resetPasswordForEmail(email)` → handle `PASSWORD_RECOVERY` event → `supabase.auth.updateUser({ password })`
- **Auth context:** Replace localStorage JWT with Supabase session management (`@supabase/ssr`)
- **API calls:** Replace FastAPI bearer token with Supabase access token

## 3. Security Assessment

### Account Enumeration
- **Risk:** Low. Supabase Auth's `resetPasswordForEmail()` returns success regardless of whether the email exists. No error message reveals account existence.
- **Mitigation:** Supabase Auth handles this natively. No additional work needed.

### Email Verification and Recovery Token Handling
- **Risk:** Medium. Recovery tokens are sent via email. If an attacker gains access to a user's email, they can reset the password.
- **Mitigation:** This is the standard password reset security model. Supabase Auth uses short-lived recovery tokens. The app should implement rate limiting on the frontend (Supabase Auth has built-in rate limiting on `resetPasswordForEmail`).

### Ownership Validation
- **Risk:** Low. The `user_auth_mapping` table links `supabase_auth_user_id` (from `auth.uid()`) to `legacy_user_id`. RLS policies enforce ownership via this mapping. Pre-creating auth.users and populating the mapping ensures the link is established before the user can access data.

### UUID-to-Legacy-User Mapping Security
- **Risk:** Low. The mapping is established during pre-creation (before the user can authenticate). The `supabase_auth_user_id` is set from the Supabase Auth Admin API response (trusted). RLS policies use `auth.uid()` which is cryptographically verified by Supabase Auth.

### Duplicate Email Handling
- **Risk:** Medium. If a Supabase Auth user already exists for an email (e.g., from a previous Google OAuth sign-in), pre-creation would fail with a duplicate email error.
- **Mitigation:** The pre-creation script must handle `AuthApiError` for duplicate emails gracefully — skip creation and look up the existing auth user. The mapping table should be populated with the existing UUID.

### RLS Compatibility
- **Risk:** Low. RLS policies already use `auth.uid()` resolved through `user_auth_mapping`. As long as the mapping is populated during pre-creation, RLS works identically.
- **No changes needed** to RLS policies or SQL functions.

### Accidental Empty Account Creation
- **Risk:** Medium. If a legacy user's email is not pre-created in `auth.users`, and they try to "sign up" instead of "reset password," Supabase Auth would create a NEW auth.users row with no link to the legacy account. The user would get an empty account with no library, profile, or history.
- **Mitigation:**
  1. Pre-create auth.users for ALL legacy users before enabling the new flow
  2. Disable public sign-up (`supabase.auth.signUp`) or require email verification before account creation
  3. Show a clear "Forgot Password" link on the login page (not "Create Account") for existing users
  4. Consider disabling public registration entirely and only allowing admin-created accounts + password recovery

## 4. Alternatives Comparison

### Option B: Native Password Reset (Recommended)
- **Pros:** No Argon2 in Edge Functions (avoids CPU limit), uses battle-tested Supabase Auth recovery flow, no custom token management, simpler architecture
- **Cons:** Requires pre-creating auth.users for all legacy users, users must have email access, significant frontend changes
- **Effort:** Medium (frontend rewrite + pre-creation script)
- **Security:** Standard (Supabase Auth recovery flow)

### Option C: Faster Argon2 Implementation
- **Pros:** Keeps existing flow, minimal frontend changes
- **Cons:** FFI support on Supabase Edge Runtime unverified (requires another Docker test), `@felix/argon2` (FFI) is 3x faster but may not work in Edge Runtime, adds complexity
- **Effort:** Low if FFI works, high if it doesn't
- **Security:** Same as current (Argon2id with strong parameters)
- **Status:** Requires further testing (N6.10.3 candidate)

### Option D: Legacy Verification Outside Edge Functions
- **Pros:** No Edge Runtime CPU limit, can use native Python Argon2
- **Cons:** Requires a separate backend service (FastAPI) to verify legacy passwords, defeats the purpose of Supabase-native auth, adds infrastructure complexity
- **Effort:** High
- **Security:** Same as current
- **Status:** Not recommended — contradicts the Supabase-native migration goal

## 5. Required Changes Summary

### Database (No SQL schema changes)
- Pre-create `auth.users` rows for all legacy users (via Supabase Admin API)
- Populate `user_auth_mapping` with the new UUID-to-integer links
- No SQL schema changes needed — existing tables support this

### Edge Functions
- **Retire:** `edge-auth-verify` (no longer needed)
- **Retire:** `edge-complete-migration` (no longer needed)
- **Keep:** `edge-map-google-user` (Google account linking still required)
- **Keep superseded:** `edge-google-oauth-callback` (not deployed)

### Frontend
- Replace FastAPI auth with Supabase Auth (`signInWithPassword`, `signUp`, `resetPasswordForEmail`, `updateUser`)
- Replace backend Google OAuth flow with `supabase.auth.signInWithOAuth({ provider: 'google' })`
- Add password recovery UI (forgot password link, recovery callback handler)
- Replace auth context (localStorage JWT → Supabase session via `@supabase/ssr`)
- Update API client to use Supabase access token instead of FastAPI JWT

### Backend (FastAPI)
- Retire auth endpoints (`/auth/login`, `/auth/register`, `/auth/google/*`) or keep for backward compatibility during transition
- Keep data endpoints (books, library, profile, recommendations) — they use the legacy integer user ID resolved via mapping

## 6. Recommended Implementation Sequence

1. **Pre-create Supabase Auth users** for all legacy users (one-time script using Admin API)
2. **Populate `user_auth_mapping`** with UUID-to-integer links
3. **Update frontend** to use Supabase Auth for login/register/recovery
4. **Add password recovery flow** (forgot password → email → reset → new password)
5. **Update Google OAuth** to use Supabase native provider
6. **Retire Edge Functions** (`edge-auth-verify`, `edge-complete-migration`)
7. **Update backend** to accept Supabase access tokens (or keep FastAPI JWT during transition)
8. **Test end-to-end** with synthetic accounts
9. **Deploy** (after all testing passes)

## 7. Remaining Unknowns and Blockers

1. **Supabase Auth user creation at scale** — How many legacy users exist? Pre-creation via Admin API may be slow for large user bases. Batch processing needed.
2. **Email delivery** — Supabase Auth's `resetPasswordForEmail()` requires SMTP configuration. Default Supabase email service has rate limits.
3. **Account enumeration via password reset** — While Supabase Auth doesn't reveal account existence, the recovery email itself is an indicator. Standard password reset security model.
4. **Users without email access** — No automated recovery path. Requires manual support process.
5. **Duplicate email handling** — If a legacy user's email was used to create a Supabase Auth account (e.g., via Google OAuth), pre-creation would fail. Must handle gracefully.
6. **Frontend complexity** — Replacing the entire auth stack is a significant frontend change. The FastAPI backend may need to remain during transition.
7. **RLS policy testing** — While policies are designed correctly, they haven't been tested with real Supabase Auth sessions.

## 8. Recommendation

**RECOMMENDED — Option B**

Option B (native password reset) is the most practical and secure path forward given the Edge Runtime CPU time limit constraint. It:

- Eliminates the Argon2 CPU time limit issue entirely
- Uses Supabase Auth's battle-tested recovery flow
- Simplifies the architecture (retires 2 of 3 Edge Functions)
- Maintains security (standard password reset model, RLS preserved)
- Leverages existing infrastructure (`user_auth_mapping`, RLS policies, Google account linking)

The main cost is a significant frontend auth rewrite, but this is a one-time migration cost that results in a simpler, more maintainable architecture.

Option C (faster Argon2) remains a viable alternative if FFI support is confirmed on the Edge Runtime, but it adds complexity and another unverified dependency. Option D contradicts the Supabase-native migration goal.

### Constraint Compliance
- No files modified ✓
- No SQL execution ✓
- No Supabase configuration changes ✓
- No Edge Function deployment ✓
- No Auth user creation ✓
- No password-reset emails sent ✓
- No MySQL access ✓
- No `.env` changes ✓
- No production secrets accessed ✓
- No Git operations ✓
- No packages installed ✓
- No external API calls ✓
