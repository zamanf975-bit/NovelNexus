/**
 * Accept usable HTTP(S) cover URLs and upgrade plain HTTP to HTTPS.
 * Mirrors normalize_cover_url() in frontend/components/book_covers.py:
 * rejects non-strings, missing hosts, and URLs embedding credentials.
 */
export function normalizeCoverUrl(value: string | null | undefined): string | null {
  if (!value || !value.trim()) return null;
  try {
    const url = new URL(value.trim());
    if (url.protocol !== "http:" && url.protocol !== "https:") return null;
    if (!url.hostname) return null;
    if (url.username || url.password) return null;
    url.protocol = "https:";
    return url.toString();
  } catch {
    return null;
  }
}

/** Split a comma-separated form input into trimmed, non-empty names (no dedupe). */
export function splitListInput(value: string): string[] {
  return value
    .split(",")
    .map((part) => part.trim())
    .filter((part) => part.length > 0);
}

export function joinList(values: string[] | null | undefined): string {
  return (values ?? []).join(", ");
}
