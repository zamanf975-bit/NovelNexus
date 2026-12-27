// NovelNexus Edge Function: edge-google-oauth-callback
// STATUS: SUPERSEDED by Supabase Auth built-in Google provider.
//
// RECOMMENDATION: Do NOT deploy this custom Edge Function. Instead, use
// Supabase Auth's native Google OAuth provider:
//
//   Frontend: supabase.auth.signInWithOAuth({ provider: 'google' })
//   Supabase handles: redirect, Google token exchange, ID token verification,
//   user creation/linking, and session issuance.
//
// Rationale:
// - Supabase Auth's Google provider is battle-tested and handles ID token
//   signature verification, issuer/audience/expiry checks automatically.
// - Custom token verification in an Edge Function reintroduces security
//   surface area with no benefit over the native provider.
// - Existing Google users (legacy users table, google_sub set) sign in via
//   the Google provider. Supabase Auth creates a new Supabase Auth user or
//   matches by email/sub. Account linking follows Supabase Auth's own rules.
// - No auto-link on email match: if a password account exists with the same
//   email but no Google identity, Supabase Auth will not auto-link (matches
//   the legacy application's takeover-safe policy).
//
// This stub is retained for reference only.

// Environment variables (Supabase dashboard -> Authentication -> Google):
//   GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
//   Redirect URL: https://<supabase-project>.supabase.co/auth/v1/callback
