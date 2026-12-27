"use client";

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { BookCover } from "@/components/book-cover";
import { sourceBadge } from "@/components/book-card";
import { ErrorAlert, LoadingBlock } from "@/components/states";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { joinList, splitListInput } from "@/lib/cover";
import { friendlyError } from "@/lib/errors";
import {
  LENGTH_OPTIONS,
  PACING_OPTIONS,
  TONE_OPTIONS,
  type Book,
  type BookUpdateRequest,
  type LengthCategory,
  type Pacing,
} from "@/lib/types";

function formatDate(value: string): string {
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleDateString();
}

export default function BookDetailsPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const bookId = Number(id);
  const { user, token, status } = useAuth();
  const [book, setBook] = useState<Book | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [addBusy, setAddBusy] = useState(false);
  const [addMsg, setAddMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const data = await api.getBook(bookId, token ?? undefined);
      setBook(data);
    } catch (err) {
      setBook(null);
      setError(friendlyError(err));
    }
  }, [bookId, token]);

  useEffect(() => {
    if (status === "loading" || !Number.isInteger(bookId)) return;
    void load();
  }, [status, bookId, load]);

  if (!Number.isInteger(bookId)) {
    return <ErrorAlert message="We couldn't find what you were looking for." />;
  }
  if (error) return <ErrorAlert message={error} />;
  if (!book) return <LoadingBlock label="Loading book details…" />;

  async function addToLibrary() {
    if (!token) return;
    setAddBusy(true);
    setAddMsg(null);
    try {
      await api.addToLibrary(book!.id, { status: "Want to Read" }, token);
      setAddMsg("Added to your library.");
      await load();
    } catch (err) {
      setAddMsg(friendlyError(err));
    } finally {
      setAddBusy(false);
    }
  }

  const meta: Array<[string, string]> = [
    ["Source", sourceBadge(book.source)],
    ["Tone", book.tone ?? "Not specified"],
    ["Pacing", book.pacing ?? "Not specified"],
    ["Length", book.length_category ?? "Not specified"],
    ["Added", formatDate(book.created_at)],
    ["Updated", formatDate(book.updated_at)],
  ];
  if (book.external_id) meta.push(["External ID", book.external_id]);

  return (
    <div className="space-y-8">
      <Link href="/discover" className="link-accent text-sm">
        ← Back to Discover
      </Link>

      <div className="flex flex-col gap-6 sm:flex-row">
        <div className="w-48 shrink-0 self-start sm:w-56">
          <BookCover title={book.title} author={book.author} coverUrl={book.cover_url} large />
        </div>
        <div className="min-w-0 flex-1">
          <h1 className="font-editorial text-3xl text-ink sm:text-4xl">
            {book.title || "Untitled book"}
          </h1>
          <p className="mt-1 text-muted">By {book.author || "Unknown author"}</p>
          {book.description ? (
            <p className="mt-4 whitespace-pre-line leading-relaxed text-ink">{book.description}</p>
          ) : (
            <p className="mt-4 text-sm text-faint">No description available for this book.</p>
          )}

          <dl className="mt-5 grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
            {meta.map(([label, value]) => (
              <div key={label} className="rounded-lg border border-soft bg-surface-2 px-3 py-2">
                <dt className="text-xs uppercase tracking-wide text-faint">{label}</dt>
                <dd className="mt-0.5 font-medium text-ink">{value}</dd>
              </div>
            ))}
          </dl>

          {book.genres.length > 0 ? (
            <div className="mt-4">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-faint">Genres</h2>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {book.genres.map((genre) => (
                  <span key={genre} className="chip">
                    {genre}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
          {book.themes.length > 0 ? (
            <div className="mt-3">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-faint">Themes</h2>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {book.themes.map((theme) => (
                  <span key={theme} className="chip">
                    {theme}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
          {book.tags.length > 0 ? (
            <div className="mt-3">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-faint">Tags</h2>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {book.tags.map((tag) => (
                  <span key={tag} className="chip">
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          ) : null}

          <div className="mt-6">
            {book.status ? (
              <p className="text-sm text-success">
                Your status: {book.status}{" "}
                <Link href="/library" className="link-accent">
                  (open library)
                </Link>
              </p>
            ) : user ? (
              <button type="button" className="btn-primary" disabled={addBusy} onClick={addToLibrary}>
                {addBusy ? "Adding…" : "Add to My Library"}
              </button>
            ) : (
              <Link href="/login" className="btn-ghost">
                Sign in to add to your library
              </Link>
            )}
            {addMsg ? <p className="mt-2 text-sm text-muted">{addMsg}</p> : null}
          </div>
        </div>
      </div>

      {user && token ? (
        <EditMetadataForm book={book} token={token} onSaved={() => void load()} />
      ) : null}
    </div>
  );
}

function EditMetadataForm({
  book,
  token,
  onSaved,
}: {
  book: Book;
  token: string;
  onSaved: () => void;
}) {
  const [genres, setGenres] = useState(joinList(book.genres));
  const [themes, setThemes] = useState(joinList(book.themes));
  const [tags, setTags] = useState(joinList(book.tags));
  const toneOptions = [...TONE_OPTIONS];
  const [tone, setTone] = useState<string>(book.tone ?? "Not specified");
  const [customTone, setCustomTone] = useState(book.tone ?? "");
  const [pacing, setPacing] = useState<string>(book.pacing ?? "Not specified");
  const [length, setLength] = useState<string>(book.length_category ?? "Not specified");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  // Keep the form in sync when navigating between books / after reload.
  useEffect(() => {
    setGenres(joinList(book.genres));
    setThemes(joinList(book.themes));
    setTags(joinList(book.tags));
    setTone(book.tone ?? "Not specified");
    setCustomTone(book.tone ?? "");
    setPacing(book.pacing ?? "Not specified");
    setLength(book.length_category ?? "Not specified");
  }, [book]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const payload: BookUpdateRequest = {
      genres: splitListInput(genres),
      themes: splitListInput(themes),
      tags: splitListInput(tags),
      tone:
        tone === "Other"
          ? customTone.trim() || null
          : tone === "Not specified"
            ? null
            : tone,
      pacing: pacing === "Not specified" ? null : (pacing as Pacing),
      length_category: length === "Not specified" ? null : (length as LengthCategory),
    };
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      await api.updateBook(book.id, payload, token);
      setDone("Book metadata saved.");
      onSaved();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="card-flat p-4">
      <h2 className="font-editorial text-xl text-ink">Edit metadata for {book.title}</h2>
      <p className="mt-1 text-sm text-muted">
        Comma-separated lists replace the current values on save.
      </p>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div>
          <label htmlFor="edit-genres" className="text-xs font-medium text-muted">
            Genres
          </label>
          <input
            id="edit-genres"
            className="input mt-1"
            value={genres}
            onChange={(e) => setGenres(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="edit-themes" className="text-xs font-medium text-muted">
            Themes
          </label>
          <input
            id="edit-themes"
            className="input mt-1"
            value={themes}
            onChange={(e) => setThemes(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="edit-tags" className="text-xs font-medium text-muted">
            Tags
          </label>
          <input
            id="edit-tags"
            className="input mt-1"
            value={tags}
            onChange={(e) => setTags(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="edit-tone" className="text-xs font-medium text-muted">
            Tone
          </label>
          <select
            id="edit-tone"
            className="input mt-1"
            value={tone}
            onChange={(e) => setTone(e.target.value)}
          >
            <option>Not specified</option>
            {toneOptions.map((option) => (
              <option key={option}>{option}</option>
            ))}
            {book.tone && !(toneOptions as readonly string[]).includes(book.tone) && book.tone !== "Not specified" ? (
              <option value={book.tone}>{book.tone}</option>
            ) : null}
          </select>
          {tone === "Other" ? (
            <input
              className="input mt-2"
              value={customTone}
              onChange={(e) => setCustomTone(e.target.value)}
              placeholder="Custom tone"
              aria-label="Custom tone"
            />
          ) : null}
        </div>
        <div>
          <label htmlFor="edit-pacing" className="text-xs font-medium text-muted">
            Pacing
          </label>
          <select
            id="edit-pacing"
            className="input mt-1"
            value={pacing}
            onChange={(e) => setPacing(e.target.value)}
          >
            <option>Not specified</option>
            {PACING_OPTIONS.map((option) => (
              <option key={option}>{option}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="edit-length" className="text-xs font-medium text-muted">
            Length
          </label>
          <select
            id="edit-length"
            className="input mt-1"
            value={length}
            onChange={(e) => setLength(e.target.value)}
          >
            <option>Not specified</option>
            {LENGTH_OPTIONS.map((option) => (
              <option key={option}>{option}</option>
            ))}
          </select>
        </div>
      </div>
      <button type="submit" className="btn-primary mt-4" disabled={busy}>
        {busy ? "Saving…" : "Save metadata"}
      </button>
      {done ? <p className="mt-2 text-sm text-success">{done}</p> : null}
      {error ? (
        <p role="alert" className="mt-2 text-sm text-danger">
          {error}
        </p>
      ) : null}
    </form>
  );
}