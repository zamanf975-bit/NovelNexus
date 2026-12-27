"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { friendlyError } from "@/lib/errors";
import type { Book } from "@/lib/types";
import { BookCover } from "./book-cover";

export function sourceBadge(source: string): string {
  return source.replace(/_/g, " ").toUpperCase();
}

export function BookCard({ book, onAdded }: { book: Book; onAdded?: () => void }) {
  const { user, token } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [added, setAdded] = useState(false);

  async function addToLibrary() {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      await api.addToLibrary(book.id, { status: "Want to Read" }, token);
      setAdded(true);
      onAdded?.();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="flex flex-col rounded-xl border border-soft bg-surface p-4 transition hover:border-[var(--border-strong)] hover:shadow-[var(--shadow)]">
      <div className="w-36 shrink-0 self-start sm:w-full">
        <BookCover title={book.title} author={book.author} coverUrl={book.cover_url} />
      </div>
      <div className="mt-3 flex min-w-0 flex-1 flex-col">
        <Link
          href={`/books/${book.id}`}
          className="font-editorial text-lg leading-snug text-ink hover:text-accent"
        >
          {book.title || "Untitled book"}
        </Link>
        <p className="mt-0.5 text-sm text-muted">By {book.author || "Unknown author"}</p>
        <p className="mt-1 text-[11px] font-semibold tracking-wider text-accent">
          {sourceBadge(book.source)}
        </p>
        {book.description ? (
          <p className="mt-2 line-clamp-3 text-sm text-muted">{book.description}</p>
        ) : null}
        {book.genres.length > 0 ? (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {book.genres.slice(0, 4).map((g) => (
              <span key={g} className="chip">
                {g}
              </span>
            ))}
          </div>
        ) : null}
        <div className="mt-auto pt-3">
          {book.status ? (
            <p className="text-xs font-medium text-success">Your status: {book.status}</p>
          ) : added ? (
            <p className="text-xs font-medium text-success">Added to your library</p>
          ) : user ? (
            <button type="button" className="btn-ghost w-full" disabled={busy} onClick={addToLibrary}>
              {busy ? "Adding…" : "Add to My Library"}
            </button>
          ) : (
            <Link href="/login" className="btn-ghost w-full">
              Sign in to add to library
            </Link>
          )}
          {error ? (
            <p role="alert" className="mt-2 text-xs text-danger">
              {error}
            </p>
          ) : null}
        </div>
      </div>
    </article>
  );
}