import { GOOGLE_AUTHORIZE_URL, isApiConfigured } from "@/lib/config";

/**
 * Continue-with-Google entry point. This is a full-page navigation to the
 * backend Authorization Code flow (GET /auth/google/authorize), preserving
 * the existing server-side state validation exactly as in Streamlit.
 * The backend redirects back to /auth/callback?sess=<one-time-code>.
 */
export function GoogleButton() {
  if (!isApiConfigured()) {
    return (
      <button type="button" className="btn-ghost w-full" disabled>
        Continue with Google (backend URL not configured)
      </button>
    );
  }
  return (
    <a href={GOOGLE_AUTHORIZE_URL} className="btn-ghost w-full">
      Continue with Google
    </a>
  );
}

/** Only same-origin relative paths are honoured as post-login targets. */
export function safeNextPath(raw: string | null): string {
  if (raw && raw.startsWith("/") && !raw.startsWith("//")) return raw;
  return "/";
}
