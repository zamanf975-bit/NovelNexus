/**
 * Frontend configuration.
 *
 * The backend base URL is environment-based only (NEXT_PUBLIC_API_URL) so the
 * same build works locally, on Vercel (Render URL), and in previews.
 * No fallback host is hard-coded in production code: when the variable is
 * unset the API client fails with a clear "not configured" error instead of
 * silently calling a wrong origin. For local development copy
 * .env.local.example to .env.local and set the value there.
 */
const raw = process.env.NEXT_PUBLIC_API_URL ?? "";

export const API_BASE_URL: string = raw.replace(/\/+$/, "");

export const isApiConfigured = (): boolean => API_BASE_URL.length > 0;

/** Full-navigation entry point for the backend Authorization Code flow. */
export const GOOGLE_AUTHORIZE_URL: string = isApiConfigured()
  ? `${API_BASE_URL}/auth/google/authorize`
  : "";
