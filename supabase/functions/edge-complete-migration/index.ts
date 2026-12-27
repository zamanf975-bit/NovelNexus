// NovelNexus Edge Function: edge-complete-migration
// Completes legacy password migration by atomically consuming the
// single-use migration token issued by edge-auth-verify, then sets the
// new Supabase Auth password via the Admin API.
//
// MIGRATION STRATEGY: Option A - Legacy Argon2 verification.
//
// CRITICAL: This Edge Function uses the service-role key (server-side only).
// Never expose it to the frontend.
//
// Token consumption is atomic: fn_consume_migration_token RPC validates
// JTI presence, expiry, and consumes it in a single UPDATE ... RETURNING
// operation, preventing concurrent replay attacks.
//
// READ-ONLY preparation: stub file, not deployed.
// Deploy with: supabase functions deploy edge-complete-migration
//
// Environment variables required (set in Supabase dashboard):
//   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, MIGRATION_JWT_SECRET

import { serve } from "https://deno.land/std@0.208.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const supabaseUrl = Deno.env.get("SUPABASE_URL")!;
const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const migrationSecret = Deno.env.get("MIGRATION_JWT_SECRET")!;

const supabase = createClient(supabaseUrl, serviceRoleKey);

interface CompleteRequest {
  migration_token: string;
  new_password: string;
}

interface CompleteResponse {
  success?: boolean;
  user_id?: string;
  error?: string;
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
    const { migration_token, new_password }: CompleteRequest = await req.json();

    if (!migration_token || !new_password) {
      return new Response(JSON.stringify({ error: "migration_token and new_password required" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 1. Parse and verify the migration token JWT
    let payload: any;
    try {
      const [headerB64, payloadB64, sigB64] = migration_token.split(".");
      if (!headerB64 || !payloadB64 || !sigB64) {
        throw new Error("Invalid token format");
      }

      // Verify HMAC-SHA256 signature
      const key = await crypto.subtle.importKey(
        "raw",
        new TextEncoder().encode(migrationSecret),
        { name: "HMAC", hash: "SHA-256" },
        false,
        ["verify"]
      );

      const signingInput = new TextEncoder().encode(`${headerB64}.${payloadB64}`);
      const sigBytes = new Uint8Array(
        atob(sigB64.replace(/-/g, "+").replace(/_/g, "/")).split("").map((c) => c.charCodeAt(0))
      );

      const valid = await crypto.subtle.verify("HMAC", key, sigBytes, signingInput);
      if (!valid) {
        throw new Error("Invalid token signature");
      }

      // Decode payload
      const payloadStr = atob(
        payloadB64.replace(/-/g, "+").replace(/_/g, "/")
      );
      payload = JSON.parse(payloadStr);

      // Check purpose
      if (payload.purpose !== "password_migration") {
        throw new Error("Invalid token purpose");
      }

      // Check expiration
      const now = Math.floor(Date.now() / 1000);
      if (payload.exp && now > payload.exp) {
        throw new Error("Token expired");
      }

      const jti = payload.jti;
      const legacyUserId = parseInt(payload.sub, 10);
      if (!jti || isNaN(legacyUserId)) {
        throw new Error("Invalid token claims");
      }
    } catch (err) {
      return new Response(JSON.stringify({ error: "Invalid or expired migration token" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 2. Atomically consume the migration token via PostgreSQL RPC.
    //    This single UPDATE ... RETURNING operation checks JTI presence,
    //    expiry, and clears it — all in one transaction. Prevents concurrent
    //    replay attacks. On success returns legacy_user_id and
    //    supabase_auth_user_id.
    const { data: consumed, error: consumeError } = await supabase.rpc(
      "fn_consume_migration_token",
      { p_jti: payload.jti }
    );

    if (consumeError || !consumed || consumed.length === 0) {
      return new Response(JSON.stringify({ error: "Invalid, expired, or already-used migration token" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    const { legacy_user_id, supabase_auth_user_id } = consumed[0];

    // 3. Bind token to exact user: verify JTI's legacy_user_id matches
    //    the token's sub claim (anti-substitution).
    if (String(legacy_user_id) !== payload.sub) {
      return new Response(JSON.stringify({ error: "Token does not match user" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 4. Validate new password strength (basic)
    if (!new_password || new_password.length < 8) {
      return new Response(JSON.stringify({ error: "Password must be at least 8 characters" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 5. Use Supabase Admin API to set the new password for the mapped
    //    Supabase Auth user. Server-side only; frontend never sees it.
    const { error: updateError } = await supabase.auth.admin.updateUserById(
      supabase_auth_user_id,
      { password: new_password }
    );

    if (updateError) {
      // Note: The token has already been consumed (JTI cleared) by the
      // atomic RPC. If the password update fails, the user can request
      // a new migration token by re-verifying their legacy password.
      // Server-side diagnostic logged without revealing secrets.
      return new Response(JSON.stringify({ error: "Failed to set password" }), {
        status: 500,
        headers: { "Content-Type": "application/json" },
      });
    }

    const response: CompleteResponse = {
      success: true,
      user_id: supabase_auth_user_id,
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
