import { normalizeCoverUrl } from "@/lib/cover";

/**
 * Book cover with a graceful typographic fallback (never a broken image),
 * mirroring render_cover() in the Streamlit app. Only usable HTTP(S) cover
 * URLs are rendered (upgraded to HTTPS); anything else falls back to type.
 * (The Streamlit Google Books lookup fallback is not migrated; books with a
 * stored cover_url display it, others show the typographic cover.)
 */
export function BookCover({
  title,
  author,
  coverUrl,
  large = false,
}: {
  title: string;
  author?: string | null;
  coverUrl?: string | null;
  large?: boolean;
}) {
  const src = normalizeCoverUrl(coverUrl);
  if (src) {
    return (
      // Plain <img>: remote cover hosts vary widely; next/image would need a
      // per-host allowlist. Aspect ratio is fixed to avoid layout shift.
      // eslint-disable-next-line @next/next/no-img-element
      <img
        src={src}
        alt={author ? `Cover of ${title} by ${author}` : `Cover of ${title}`}
        loading="lazy"
        referrerPolicy="no-referrer"
        className={`w-full rounded-md object-cover ${large ? "aspect-[2/3]" : "aspect-[2/3]"}`}
      />
    );
  }

  const seed = [...title].reduce((acc, ch) => acc + ch.charCodeAt(0), 0);
  const hue = 222 + (seed % 60);
  return (
    <div
      aria-label={author ? `Cover of ${title} by ${author}` : `Cover of ${title}`}
      role="img"
      className={`flex w-full flex-col justify-between rounded-md border border-[var(--border)] p-3 ${
        large ? "aspect-[2/3]" : "aspect-[2/3]"
      }`}
      style={{
        background: `linear-gradient(160deg, hsl(${hue} 38% 72%), hsl(${(hue + 40) % 360} 45% 88%))`,
      }}
    >
      <div>
        <p className={`font-editorial leading-snug text-[var(--text)] ${large ? "text-2xl" : "text-sm"}`}>
          {title || "Untitled book"}
        </p>
        <p className={`mt-1 text-[var(--muted)] ${large ? "text-base" : "text-xs"}`}>
          {author || "Unknown author"}
        </p>
      </div>
      <p className="text-[11px] font-semibold tracking-[0.2em] text-[var(--accent)]">
        NOVELNEXUS
      </p>
    </div>
  );
}