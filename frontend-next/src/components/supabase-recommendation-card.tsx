import Link from "next/link";
import { BookCover } from "./book-cover";
import { sourceBadge } from "./book-card";
import type { RecommendationMode, ScoredBook } from "@/lib/recommendations";

export function SupabaseRecommendationCard({
  item,
  rank,
  mode,
}: {
  item: ScoredBook;
  rank: number;
  mode: RecommendationMode;
}) {
  const { book, reasons } = item;
  return (
    <article className="flex flex-col gap-4 rounded-xl border border-soft bg-surface p-4 transition hover:border-[var(--border-strong)] sm:flex-row">
      <div className="w-32 shrink-0 self-start sm:w-36">
        <BookCover title={book.title} author={book.author} coverUrl={book.cover_url} />
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <Link
              href={`/books/${book.id}`}
              className="font-editorial text-xl text-ink hover:text-accent"
            >
              {book.title || "Untitled book"}
            </Link>
            <p className="mt-0.5 text-sm text-muted">By {book.author || "Unknown author"}</p>
          </div>
          <span className="shrink-0 rounded-md bg-accent-soft px-2 py-1 text-xs font-semibold text-accent">
            #{rank}
          </span>
        </div>
        <p className="mt-1 text-[11px] font-semibold tracking-wider text-accent">
          {sourceBadge(book.source)}
        </p>
        {book.description ? (
          <p className="mt-2 line-clamp-4 text-sm text-muted">{book.description}</p>
        ) : null}
        <div className="mt-2 flex flex-wrap gap-1.5">
          {book.genres.slice(0, 4).map((name) => (
            <span key={`g-${name}`} className="chip">
              {name}
            </span>
          ))}
          {book.themes.slice(0, 4).map((name) => (
            <span key={`t-${name}`} className="chip border-[var(--border-strong)] text-muted">
              {name}
            </span>
          ))}
          {book.tags.slice(0, 4).map((name) => (
            <span key={`tg-${name}`} className="chip border-[var(--border-strong)] text-muted">
              {name}
            </span>
          ))}
        </div>
        <div className="mt-3 rounded-lg border border-soft bg-surface-2 px-3 py-2">
          <p className="text-xs font-semibold uppercase tracking-wide text-muted">
            {mode === "browse" ? "Catalog entry" : "Why this match"}
          </p>
          {mode === "browse" ? (
            <p className="mt-1 text-sm text-muted">
              No preferences applied. Add a description or choose genre/theme for a ranked recommendation.
            </p>
          ) : reasons.length > 0 ? (
            <ul className="mt-1 list-inside list-disc text-sm text-muted">
              {reasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-1 text-sm text-muted">
              Matched on catalog metadata (title, description, genres, themes, tags).
            </p>
          )}
        </div>
      </div>
    </article>
  );
}