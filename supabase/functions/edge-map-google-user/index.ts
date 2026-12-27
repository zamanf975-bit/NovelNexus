// NovelNexus Edge Function: edge-map-google-user
// Maps a Supabase Auth Google-authenticated user to their legacy account
// (if one exists). Used after frontend completes Supabase native Google
// OAuth (signInWithOAuth({ provider: 'google' })).
//
// Security properties:
// - Identity comes from the verified Supabase Auth session (access token),
//   never from unverified client-supplied email or user_metadata.
// - Uses authUser.identities[].id (provider identity ID from the verified
//   OAuth provider) as the Google sub, NOT user_metadata.sub (client-editable).
// - Only maps if the legacy account exists AND is a Google account
//   (auth_provider = "google") with a matching google_sub.
// - Never auto-links a Google Supabase Auth user to a legacy password
//   account based on email match alone (takeover-safe).
// - Prevents duplicate mappings.
//
// READ-ONLY preparation: stub file, not deployed.
// Deploy with: supabase functions deploy edge-map-google-user
//
// Environment variables required (set in Supabase dashboard):
//   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY

import { serve } from "https://deno.land/std@0.208.0/http/server.ts";
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const supabaseUrl = Deno.env.get("SUPABASE_URL")!;
const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;

const supabase = createClient(supabaseUrl, serviceRoleKey);

interface MapRequest {
  access_token: string;
}

interface MapResponse {
  mapped?: boolean;
  legacy_user_id?: number;
  supabase_auth_user_id?: string;
  email?: string;
  error?: string;
}

function getGoogleSub(authUser: any): string | null {
  // The verified Google identity comes from auth.identities[], populated by
  // Supabase Auth after successful OAuth. user_metadata is client-editable
  // and must NOT be trusted for identity proof.
  const identities = authUser.identities as any[] | undefined;
  if (!identities || identities.length === 0) return null;
  const googleIdentity = identities.find(
    (id) => id.provider === "google"
  );
  return googleIdentity?.id ?? null;
}

serve(async (req: Request): Promise<Response> => {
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
    const { access_token }: MapRequest = await req.json();

    if (!access_token) {
      return new Response(JSON.stringify({ error: "access_token required" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 1. Verify the Supabase Auth session (server-side, never trust client)
    const { data: userData, error: userError } = await supabase.auth.getUser(
      access_token
    );

    if (userError || !userData?.user) {
      return new Response(JSON.stringify({ error: "Invalid session" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    const authUser = userData.user;
    const supabaseAuthUserId = authUser.id;
    const email = authUser.email;

    if (!email) {
      return new Response(JSON.stringify({ error: "No email in session" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 2. Extract verified Google sub from the session identities
    const googleSub = getGoogleSub(authUser);
    if (!googleSub) {
      return new Response(JSON.stringify({ error: "No verified Google identity in session" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 3. Look up legacy user by email (server-side only)
    const { data: legacyUser, error: lookupError } = await supabase
      .from("users")
      .select("id, email, username, auth_provider, google_sub")
      .eq("email", email)
      .maybeSingle();

    if (lookupError) {
      return new Response(JSON.stringify({ error: "Lookup failed" }), {
        status: 500,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 4. No legacy account → new Google user, no mapping needed
    if (!legacyUser) {
      return new Response(JSON.stringify({
        mapped: false,
        supabase_auth_user_id: supabaseAuthUserId,
        email,
      }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 5. Legacy account is a password account → refuse auto-link
    //    Takeover-safe: email match alone is insufficient.
    if (legacyUser.auth_provider === "password") {
      return new Response(JSON.stringify({
        mapped: false,
        error: "Account exists with password. Use password migration instead.",
        legacy_user_id: legacyUser.id,
      }), {
        status: 409,
        headers: { "Content-Type": "application/json" },
      });
    }

    // 6. Legacy account is a Google account → verify google_sub match
    if (legacyUser.auth_provider === "google") {
      if (!legacyUser.google_sub) {
        return new Response(JSON.stringify({
          mapped: false,
          error: "Legacy Google account has no google_sub on record.",
        }), {
          status: 409,
          headers: { "Content-Type": "application/json" },
        });
      }

      // Compare verified Google sub against legacy google_sub
      if (legacyUser.google_sub !== googleSub) {
        return new Response(JSON.stringify({
          mapped: false,
          error: "Google identity mismatch.",
        }), {
          status: 409,
          headers: { "Content-Type": "application/json" },
        });
      }

      // 7. Check if mapping already exists (prevent duplicates)
      const { data: existingMapping } = await supabase
        .from("user_auth_mapping")
        .select("supabase_auth_user_id")
        .eq("legacy_user_id", legacyUser.id)
        .maybeSingle();

      if (existingMapping && existingMapping.supabase_auth_user_id) {
        return new Response(JSON.stringify({
          mapped: true,
          legacy_user_id: legacyUser.id,
          supabase_auth_user_id: existingMapping.supabase_auth_user_id,
          email: legacyUser.email,
        }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }

      // 8. Create the mapping
      const { error: insertError } = await supabase
        .from("user_auth_mapping")
        .insert({
          legacy_user_id: legacyUser.id,
          supabase_auth_user_id: supabaseAuthUserId,
        });

      if (insertError) throw insertError;

      return new Response(JSON.stringify({
        mapped: true,
        legacy_user_id: legacyUser.id,
        supabase_auth_user_id: supabaseAuthUserId,
        email: legacyUser.email,
      }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }

    // Unknown auth_provider — refuse
    return new Response(JSON.stringify({ error: "Unsupported account type" }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  } catch (err) {
    return new Response(JSON.stringify({ error: "Internal error" }), {
      status: 500,
      headers: { "Content-Type": "application/json" },
    });
  }
});
