export type ApiErrorKind =
  | "api"
  | "timeout"
  | "network"
  | "not-configured"
  | "parse";

export class ApiError extends Error {
  readonly status?: number;
  readonly kind: ApiErrorKind;

  constructor(message: string, opts?: { status?: number; kind?: ApiErrorKind }) {
    super(message);
    this.name = "ApiError";
    this.status = opts?.status;
    this.kind = opts?.kind ?? "api";
  }
}

/**
 * Extract a human-readable message from a FastAPI error body.
 * Handles {detail: string}, plain-string bodies, and 422 validation arrays.
 */
export function extractDetail(data: unknown, fallback: string): string {
  if (typeof data === "string" && data.trim()) return data;
  if (data && typeof data === "object" && "detail" in data) {
    const detail = (data as { detail: unknown }).detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => {
          if (item && typeof item === "object") {
            const rec = item as { loc?: unknown; msg?: unknown };
            const field = Array.isArray(rec.loc)
              ? rec.loc.filter((p) => p !== "body").join(".")
              : "";
            const msg = typeof rec.msg === "string" ? rec.msg : "Invalid value";
            return field ? `${field}: ${msg}` : msg;
          }
          return String(item);
        })
        .filter(Boolean);
      if (messages.length) return messages.join("; ");
    }
  }
  return fallback;
}

/**
 * Translate technical API errors into calm, user-facing messages.
 * Mirrors friendly_error() in frontend/app.py, plus configuration guidance.
 */
export function friendlyError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.kind === "not-configured") {
      return "The frontend is not configured with a backend URL (NEXT_PUBLIC_API_URL). Set it and redeploy/restart the frontend.";
    }
    if (err.kind === "timeout") {
      return "That took longer than expected. Please try again.";
    }
    if (err.kind === "network") {
      return "Cannot reach the NovelNexus server. Make sure the backend is running.";
    }
    if (err.kind === "parse") {
      return "The server returned an unexpected response. Please try again.";
    }
    return friendlyMessage(err.message);
  }
  if (err instanceof Error) return friendlyMessage(err.message);
  return "Something went wrong. Please try again.";
}

function friendlyMessage(message: string): string {
  const low = message.toLowerCase();
  if (low.includes("connect") || low.includes("cannot reach")) {
    return "Cannot reach the NovelNexus server. Make sure the backend is running.";
  }
  if (low.includes("too long") || low.includes("timed out") || low.includes("timeout")) {
    return "That took longer than expected. Please try again.";
  }
  if (
    low.includes("incorrect") ||
    low.includes("invalid credentials") ||
    low.includes("unauthorized") ||
    low.includes("invalid email or password")
  ) {
    return "The email or password you entered is incorrect.";
  }
  if (low.includes("already") && (low.includes("exist") || low.includes("registered"))) {
    return "An account with that email or username already exists.";
  }
  if (low.includes("not found")) {
    return "We couldn't find what you were looking for.";
  }
  return message;
}
