/**
 * Supabase client configuration for NovelNexus frontend.
 *
 * Initializes the Supabase client using environment variables. The anon key
 * is safe to expose in the browser; RLS policies enforce row-level access.
 *
 * Required environment variables:
 *   NEXT_PUBLIC_SUPABASE_URL  - Supabase project URL
 *   NEXT_PUBLIC_SUPABASE_ANON_KEY - Supabase anon key (public)
 *
 * No secrets are stored here. Do not add NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY
 * (must never be exposed to the frontend).
 */

import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";

let cachedClient: SupabaseClient | null = null;

function readConfig(): { url: string; key: string } | null {
  const rawUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!rawUrl || !key) return null;
  // Normalize: strip any trailing path (e.g. /rest/v1/) so the Supabase
  // client can construct its own REST URL. A misconfigured env var that
  // includes the REST path would otherwise produce double-nested URLs.
  const url = rawUrl.replace(/\/rest\/v1\/?$/i, "").replace(/\/+$/, "");
  return { url, key };
}

export function isSupabaseConfigured(): boolean {
  return readConfig() !== null;
}

export function getSupabaseBrowserClient(): SupabaseClient | null {
  if (typeof window === "undefined") return null;
  if (cachedClient) return cachedClient;
  const config = readConfig();
  if (!config) return null;
  cachedClient = createBrowserClient(config.url, config.key);
  return cachedClient;
}