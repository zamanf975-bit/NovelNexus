// NovelNexus Edge Function: edge-auth-verify
// Verifies existing Argon2id password hashes for legacy users, creates or
// links a Supabase Auth account, and issues a short-lived migration token.
//
// MIGRATION STRATEGY: Option A - Legacy Argon2 verification in Edge Functions.
//
// EVIDENCE:
//   - CPU timing measured: ~100ms average, 105.6ms max (5 iterations)
//   - Supabase Edge Functions Free CPU limit: 2000ms
//   - Margin: ~19x under limit on local hardware
//   - Memory: Argon2id m=65536 KiB = 64 MB, well within 256 MB limit
//
// RISK:
//   - Library is pure WebAssembly (no FFI), compatible with Supabase Edge
//     Functions (Deno-based). WASM compilation and memory allocation are
//     handled by the Edge Runtime.
//   - If WASM is unavailable, fall back to Option B
//     (forced-password-reset via native Supabase Auth).
//
// ARGON2 LIBRARY:
//   - Library: @rabbit-company/argon2id 2.2.0 (jsr:@rabbit-company/argon2id)
//   - Import: jsr:@rabbit-company/argon2id@2.2.0
//   - API: verify(hashEncoded: string, message: string): Promise<boolean>
//   - Accepts full PHC-format argon2id hash strings from any Argon2 implementation
//   - Pure WebAssembly (compiled from RustCrypto argon2 crate) - no FFI required
//   - Works with Deno, Cloudflare Workers, Node.js, Bun, Browsers
//   - Default params: m=16 (2^16 KiB = 64 MB), t=3, p=4 - matches pwdlib.recommended()
//   - JSR Score 100%, MIT License
//
// READ-ONLY preparation: stub file, not deployed.
// Deploy with: supabase functions deploy edge-auth-verify
//
// Environment variables required (set in Supabase dashboard):
//   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, MIGRATION_JWT_SECRET

import { serve } from "https://deno.land/std@0.208.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

// Argon2id verification library - pure WebAssembly, no FFI required.
// Works in Supabase Edge Functions (Deno-based).
// Pin to 2.2.0 for reproducibility.
import Argon2id from "jsr:@rabbit-company/argon2id@2.2.0";

const supabaseUrl = Deno.env.get("SUPABASE_URL")!;
const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const migrationSecret = Deno.env.get("MIGRATION_JWT_SECRET")!;

const supabase = createClient(supabaseUrl, serviceRoleKey);

// Legacy Argon2id parameters from pwdlib.recommended().
const EXPECTED_ARGON2_PARAMS = { m: 65536, t: 3, p: 4 };

// Maximum allowed PHC string length to prevent resource exhaustion.
const MAX_PHC_LENGTH = 512;

// Reasonable bounds for decoded salt and hash lengths.
const MIN_SALT_BYTES = 8;
const MAX_SALT_BYTES = 64;
const MIN_HASH_BYTES = 16;
const MAX_HASH_BYTES = 128;

// Migration token expires in 15 minutes.
const MIGRATION_TOKEN_TTL_SECONDS = 900;

/**
 * Validate PHC structure and parameters before invoking the WASM argon2
 * verifier. Rejects malformed or unexpectedly parameterized hashes so that
 * no untrusted PHC string can trigger excessive WASM memory allocation.
 *
 * @throws Error if the PHC string is invalid, uses the wrong algorithm,
 *         version, or parameters, or has malformed Base64 salt/hash.
 */
function validatePhcHash(phcHash: string): void {
  if (typeof phcHash !== "string" || phcHash.length === 0) {
    throw new Error("Hash must be a non-empty string");
  }
  if (phcHash.length > MAX_PHC_LENGTH) {
    throw new Error("Hash exceeds maximum allowed length");
  }

  const parts = phcHash.split("$");
  // PHC format: $algorithm$version$params$salt$hash
  // Expected: ['', 'argon2id', 'v=19', 'm=65536,t=3,p=4', '<salt>', '<hash>']
  if (parts.length !== 6) throw new Error("Invalid PHC hash structure");

  if (parts[0] !== "") throw new Error("PHC hash must start with '$'");
  if (parts[1] !== "argon2id") throw new Error("Unsupported algorithm");
  if (parts[2] !== "v=19") throw new Error("Unsupported argon2 version");

  // Parse and validate parameters
  const paramsPart = parts[3];
  const params: Record<string, number> = {};
  for (const kv of paramsPart.split(",")) {
    const [k, v] = kv.split("=", 2);
    if (k && v !== undefined) {
      const parsed = parseInt(v, 10);
      if (Number.isNaN(parsed)) throw new Error("Invalid parameter value");
      params[k] = parsed;
    }
  }

  const requiredKeys = ["m", "t", "p"];
  for (const key of requiredKeys) {
    if (!(key in params)) throw new Error(`Missing parameter: ${key}`);
    if (params[key] !== EXPECTED_ARGON2_PARAMS[key as keyof typeof EXPECTED_ARGON2_PARAMS]) {
      throw new Error(`Unsupported parameter: ${key}=${params[key]}`);
    }
  }
  // Reject any unexpected extra parameters
  for (const key of Object.keys(params)) {
    if (!requiredKeys.includes(key)) {
      throw new Error(`Unexpected parameter: ${key}`);
    }
  }

  // Validate salt and hash Base64 syntax
  const saltB64 = parts[4];
  const hashB64 = parts[5];
  if (!saltB64 || !hashB64) throw new Error("Empty salt or hash");

  // PHC uses unpadded standard Base64 (may contain + and /)
  const b64Regex = /^[A-Za-z0-9+\/]*$/;
  if (!b64Regex.test(saltB64)) throw new Error("Invalid salt Base64");
  if (!b64Regex.test(hashB64)) throw new Error("Invalid hash Base64");

  // Decode and check lengths
  const saltBytes = atob(saltB64).length;
  const hashBytes = atob(hashB64).length;
  if (saltBytes < MIN_SALT_BYTES || saltBytes > MAX_SALT_BYTES) {
    throw new Error("Salt length out of range");
  }
  if (hashBytes < MIN_HASH_BYTES || hashBytes > MAX_HASH_BYTES) {
    throw new Error("Hash length out of range");
  }
}

/**
 * Verify a plaintext password against a PHC-format argon2id hash.
 *
 * PHC structure and parameters are validated before invoking the WASM
 * verifier to prevent resource exhaustion from untrusted input.
 *
 * @throws Error if the hash format is invalid or the argon2 library
 *         is unavailable/incompatible.
 */
async function verifyArgon2idPassword(
  password: string,
  phcHash: string
): Promise<boolean> {
  validatePhcHash(phcHash);
  return Argon2id.verify(phcHash, password);
}

interface VerifyRequest {
  email: string;
  password: string;
}

interface VerifyResponse {
  migration_token?: string;
  user?: { id: string; email: string; username: string };
  already_migrated?: boolean;
  error?: string;
}

/**
 * Mint a signed, short-lived migration token (JWT, HMAC-SHA256).
 * The JTI is recorded in user_auth_mapping for single-use enforcement.
 */
async function mintMigrationToken(
  legacyUserId: number,
  secret: string
): Promise<{ token: string; jti: string; exp: number }> {
  const jti = crypto.randomUUID();
  const now = Math.floor(Date.now() / 1000);
  const exp = now + MIGRATION_TOKEN_TTL_SECONDS;

  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );

  const header = btoa(
    JSON.stringify({ alg: "HS256", typ: "JWT" })
  ).replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");

  const payload = btoa(
    JSON.stringify({
      sub: String(legacyUserId),
      jti,
      purpose: "password_migration",
      iat: now,
      exp,
    })
  ).replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");

  const signingInput = new TextEncoder().encode(`${header}.${payload}`);
  const signature = await crypto.subtle.sign("HMAC", key, signingInput);
  const sigB64 = btoa(String.fromCharCode(...new Uint8Array(signature)))
    .replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");

  return { token: `${header}.${payload}.${sigB64}`, jti, exp };
}

/**
 * Ensure a Supabase Auth user exists for the given email, returning its UUID.
 * Creates one via the Admin API if none exists (password set later via
 * migration flow).
 */
async function ensureSupabaseAuthUser(email: string): Promise<string> {
  // Look up existing Auth user by email
  const { data: users, error: listError } = await supabase.auth.admin.listUsers();
  if (listError) throw listError;

  const existing = users?.users.find((u) => u.email === email);
  if (existing) return existing.id;

  // Create a new Supabase Auth user (email not yet confirmed).
  // The password will be set by edge-complete-migration.
  const { data: created, error: createError } = await supabase.auth.admin.createUser({
    email,
    email_confirm: false,
  });
  if (createError) throw createError;
  if (!created.user) throw new Error("Failed to create Supabase Auth user");

  return created.user.id;
}

serve(async (req: Request): Promise<Response> => {
  // Handle CORS preflight
  if (req.method === "OPTIONS") {
    return new Response("ok", {
      headers: {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
      },
    });
  }

  if (req.method !== "POST") {
    return new Response(JSON.stringify({ error: "Method not allowed" }), {
      status: 405,
      headers: { "Content-Type": "application/json" },
    });
  }

  try {
    const { email, password }: VerifyRequest = await req.json();

    if (!email || !password) {
      return new Response(JSON.stringify({ error: "email and password required" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 1. Look up legacy user by email (service-role key bypasses RLS)
    const { data: legacyUser, error: lookupError } = await supabase
      .from("users")
      .select("id, email, username, hashed_password, auth_provider, google_sub")
      .eq("email", email)
      .maybeSingle();

    if (lookupError || !legacyUser) {
      // Don't reveal whether email exists
      return new Response(JSON.stringify({ error: "Invalid credentials" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 2. Reject Google-only accounts (no legacy password to verify)
    if (legacyUser.auth_provider === "google" && !legacyUser.hashed_password) {
      return new Response(JSON.stringify({ error: "Use Google Sign-In instead" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 3. Check if already migrated (mapping exists with supabase_auth_user_id)
    const { data: existingMapping } = await supabase
      .from("user_auth_mapping")
      .select("supabase_auth_user_id, migration_jti")
      .eq("legacy_user_id", legacyUser.id)
      .maybeSingle();

    if (existingMapping && existingMapping.supabase_auth_user_id) {
      return new Response(JSON.stringify({
        already_migrated: true,
        error: "Account already migrated to Supabase Auth. Use native login.",
      }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 4. Verify Argon2id password against preserved legacy hash
    let passwordValid = false;
    try {
      passwordValid = await verifyArgon2idPassword(password, legacyUser.hashed_password);
    } catch (err) {
      // Hash format error or library incompatibility — treat as invalid credentials
      return new Response(JSON.stringify({ error: "Invalid credentials" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    if (!passwordValid) {
      return new Response(JSON.stringify({ error: "Invalid credentials" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 5. Ensure Supabase Auth account exists for this email
    const supabaseAuthUserId = await ensureSupabaseAuthUser(email);

    // 6. Create or update the identity mapping
    const mappingUpsert = await supabase
      .from("user_auth_mapping")
      .upsert(
        {
          legacy_user_id: legacyUser.id,
          supabase_auth_user_id: supabaseAuthUserId,
        },
        { onConflict: "legacy_user_id" }
      );

    if (mappingUpsert.error) throw mappingUpsert.error;

    // 7. Mint short-lived, single-use migration token
    const { token, jti, exp } = await mintMigrationToken(legacyUser.id, migrationSecret);

    // 8. Store JTI + expiry in mapping for single-use enforcement
    await supabase
      .from("user_auth_mapping")
      .update({
        migration_jti: jti,
        migration_expires_at: new Date(exp * 1000).toISOString(),
      })
      .eq("legacy_user_id", legacyUser.id);

    const response: VerifyResponse = {
      migration_token: token,
      user: {
        id: String(legacyUser.id),
        email: legacyUser.email,
        username: legacyUser.username,
      },
    };

    return new Response(JSON.stringify(response), {
      status: 200,
      headers: {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
      },
    });
  } catch (err) {
    return new Response(JSON.stringify({ error: "Internal error" }), {
      status: 500,
      headers: { "Content-Type": "application/json" },
    });
  }
});
