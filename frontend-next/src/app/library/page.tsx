"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import { BookCover } from "@/components/book-cover";
import { EmptyState, ErrorAlert, LoadingBlock, Notice } from "@/components/states";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { friendlyError } from "@/lib/errors";
import {
  READING_STATUSES,
  type LibraryEntry,
  type ReadingStatus,
} from "@/lib/types";

type Shelf = "all" | ReadingStatus | "favorites";

const SHELF_ORDER: Shelf[] = [
  "all",
  "Want to Read",
  "Reading",
  "Completed",
  "On Hold",
  "Dropped",
  "favorites",
];

const SHELF_LABELS: Record<Shelf, string> = {
  all: "All",
  "Want to Read": "Want to Read",
  Reading: "Reading",
  Completed: "Completed",
  "On Hold": "On Hold",
  Dropped: "Dropped",
  favorites: "Favorites (4–5★)",
};

function isFavorite(entry: LibraryEntry): boolean {
  return entry.rating != null && entry.rating >= 4 && entry.rating <= 5;
}

export default function LibraryPage() {
  const { user, token, status } = useAuth();
  const [entries, setEntries] = useState<LibraryEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [shelf, setShelf] = useState<Shelf>("all");

  const load = useCallback(async () => {
    if (!token) return;
    try {
      const data = await api.getLibrary(token);
      setEntries(data);
      setError(null);
    } catch (err) {
      setEntries(null);
      setError(friendlyError(err));
    }
  }, [token]);

  useEffect(() => {
    if (status === "authenticated") void load();
  }, [status, load]);

  const counts = useMemo(() => {
    const list = entries ?? [];
    const result: Record<Shelf, number> = {
      all: list.length,
      "Want to Read": 0,
      Reading: 0,
      Completed: 0,
      "On Hold": 0,
      Dropped: 0,
      favorites: 0,
    };
    for (const entry of list) {
      result[entry.status] += 1;
      if (isFavorite(entry)) result.favorites += 1;
    }
    return result;
  }, [entries]);

  const visible = useMemo(() => {
    if (!entries) return [];
    return entries.filter((entry) => {
      if (shelf === "all") return true;
      if (shelf === "favorites") return isFavorite(entry);
      return entry.status === shelf;
    });
  }, [entries, shelf]);

  if (status === "loading") return <LoadingBlock label="Loading your library…" />;
  if (!user) {
    return (
      <Notice>
        Please{" "}
        <Link href="/login" className="link-accent">
          log in
        </Link>{" "}
        to view your personal library.
      </Notice>
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="eyebrow">Your reading life</p>
        <h1 className="mt-1 font-editorial text-3xl text-ink sm:text-4xl">My Library</h1>
        <p className="lede mt-1">
          Track what you want to read, are reading, and have finished. Shelves use status and
          your personal 4–5★ ratings.
        </p>
      </header>

      {error ? <ErrorAlert message={error} /> : null}
      {entries === null && !error ? (
        <LoadingBlock label="Loading your library…" />
      ) : entries && entries.length === 0 ? (
        <EmptyState
          title="Your library is empty"
          detail="Add books from Discover to start tracking your reading."
        />
      ) : (
        <>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Library shelves">
              {SHELF_ORDER.map((key) => {
                const active = shelf === key;
                return (
                  <button
                    key={key}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setShelf(key)}
                    className={`whitespace-nowrap rounded-full border px-3 py-1.5 text-sm font-medium transition ${
                      active
                        ? "border-accent bg-accent text-accent-contrast"
                        : "border-soft bg-surface text-muted hover:bg-surface-2 hover:text-ink"
                    }`}
                  >
                    {SHELF_LABELS[key]} ({counts[key]})
                  </button>
                );
              })}
            </div>
            <p className="text-xs text-faint">
              Showing {visible.length} of {entries?.length ?? 0} books
            </p>
          </div>

          {visible.length === 0 ? (
            <EmptyState
              title={
                shelf === "favorites"
                  ? "No favorites yet"
                  : `Nothing in "${SHELF_LABELS[shelf]}" yet`
              }
              detail={
                shelf === "favorites"
                  ? "Rate a finished or reading book 4 or 5 stars to add it to your favorites shelf."
                  : "Change a book's status in its card, or add a new book from Discover."
              }
              action={
                shelf === "favorites" ? undefined : (
                  <Link href="/discover" className="btn-ghost">
                    Browse Discover
                  </Link>
                )
              }
            />
          ) : (
            <div className="space-y-4">
              {visible.map((entry) => (
                <LibraryEntryCard
                  key={entry.book_id}
                  entry={entry}
                  token={token!}
                  onChanged={() => void load()}
                />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

function LibraryEntryCard({
  entry,
  token,
  onChanged,
}: {
  entry: LibraryEntry;
  token: string;
  onChanged: () => void;
}) {
  const [entryStatus, setEntryStatus] = useState<ReadingStatus>(entry.status);
  const [rating, setRating] = useState<string>(entry.rating ? String(entry.rating) : "");
  const [chapters, setChapters] = useState<string>(
    entry.chapters_read != null ? String(entry.chapters_read) : "0",
  );
  const [notes, setNotes] = useState(entry.personal_notes ?? "");
  const [busy, setBusy] = useState(false);
  const [removeBusy, setRemoveBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onSave(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await api.updateLibraryEntry(
        entry.book_id,
        {
          status: entryStatus,
          rating: rating === "" ? null : Number(rating),
          chapters_read: chapters.trim() === "" ? null : Number(chapters),
          personal_notes: notes.trim() || null,
        },
        token,
      );
      setMessage("Library entry updated.");
      onChanged();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  async function onRemove() {
    setRemoveBusy(true);
    setError(null);
    setMessage(null);
    try {
      await api.removeFromLibrary(entry.book_id, token);
      setMessage("Removed from your library.");
      onChanged();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setRemoveBusy(false);
    }
  }

  const book = entry.book;
  return (
    <article className="card-flat p-4">
      <div className="flex flex-col gap-4 sm:flex-row">
        <div className="w-28 shrink-0 self-start">
          <BookCover title={book.title} author={book.author} coverUrl={book.cover_url} />
        </div>
        <div className="min-w-0 flex-1">
          <Link
            href={`/books/${entry.book_id}`}
            className="font-editorial text-xl text-ink hover:text-accent"
          >
            {book.title}
          </Link>
          <p className="text-sm text-muted">By {book.author || "Unknown author"}</p>
          <p className="mt-1 text-xs text-faint">
            Added {new Date(entry.date_added).toLocaleDateString()}
          </p>

          <form onSubmit={onSave} className="mt-3 grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor={`status-${entry.book_id}`} className="text-xs font-medium text-muted">
                Reading status
              </label>
              <select
                id={`status-${entry.book_id}`}
                className="input mt-1"
                value={entryStatus}
                onChange={(e) => setEntryStatus(e.target.value as ReadingStatus)}
              >
                {READING_STATUSES.map((status) => (
                  <option key={status}>{status}</option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor={`rating-${entry.book_id}`} className="text-xs font-medium text-muted">
                Personal rating (1–5)
              </label>
              <select
                id={`rating-${entry.book_id}`}
                className="input mt-1"
                value={rating}
                onChange={(e) => setRating(e.target.value)}
              >
                <option value="">Not rated</option>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor={`chapters-${entry.book_id}`} className="text-xs font-medium text-muted">
                Chapters read
              </label>
              <input
                id={`chapters-${entry.book_id}`}
                type="number"
                min={0}
                className="input mt-1"
                value={chapters}
                onChange={(e) => setChapters(e.target.value)}
              />
            </div>
            <div className="sm:col-span-2">
              <label htmlFor={`notes-${entry.book_id}`} className="text-xs font-medium text-muted">
                Personal notes
              </label>
              <textarea
                id={`notes-${entry.book_id}`}
                className="input mt-1 min-h-16"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </div>
            <div className="flex flex-wrap items-center gap-2 sm:col-span-2">
              <button type="submit" className="btn-primary" disabled={busy}>
                {busy ? "Saving…" : "Save changes"}
              </button>
              <button
                type="button"
                className="btn-danger"
                disabled={removeBusy}
                onClick={onRemove}
              >
                {removeBusy ? "Removing…" : "Remove from My Library"}
              </button>
            </div>
          </form>
          {message ? <p className="mt-2 text-sm text-success">{message}</p> : null}
          {error ? (
            <p role="alert" className="mt-2 text-sm text-danger">
              {error}
            </p>
          ) : null}
        </div>
      </div>
    </article>
  );
}