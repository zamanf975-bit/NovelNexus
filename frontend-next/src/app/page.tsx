"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BookCard } from "@/components/book-card";
import { EmptyState, ErrorAlert, LoadingBar, Notice } from "@/components/states";
import { api } from "@/lib/api";
import { isApiConfigured } from "@/lib/config";
import { useAuth } from "@/lib/auth";
import { friendlyError } from "@/lib/errors";
import type { Book } from "@/lib/types";

const GENRE_TILES = [
  { label: "Progression Fantasy", genre: "Progression Fantasy", blurb: "Power, progression, payoff." },
  { label: "Epic Fantasy", genre: "Epic Fantasy", blurb: "Vast worlds and old magic." },
  { label: "Fantasy", genre: "Fantasy", blurb: "Every kind of wonder." },
  { label: "Science Fiction", genre: "Science Fiction", blurb: "Futures near and far." },
];

export default function HomePage() {
  const router = useRouter();
  const { token, status } = useAuth();
  const [query, setQuery] = useState("");
  const [featured, setFeatured] = useState<Book[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const apiConfigured = isApiConfigured();

  useEffect(() => {
    if (!apiConfigured || status === "loading") return;
    let cancelled = false;
    (async () => {
      try {
        const books = await api.listBooks({ limit: 4, sort: "asc", token: token ?? undefined });
        if (!cancelled) setFeatured(books);
      } catch (err) {
        if (!cancelled) setError(friendlyError(err));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiConfigured, status, token]);

  function onSearch(e: FormEvent) {
    e.preventDefault();
    const q = query.trim();
    router.push(q ? `/discover?search=${encodeURIComponent(q)}` : "/discover");
  }

  return (
    <div className="space-y-14">
      <section className="grid gap-10 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)] lg:items-center">
        <div className="max-w-2xl">
          <p className="eyebrow">Beyond the last page</p>
          <h1 className="mt-3 font-editorial text-4xl leading-tight text-ink sm:text-5xl">
            Find your next obsession.
          </h1>
          <p className="lede mt-4 text-base sm:text-lg">
            Not just another book recommendation. Discover stories that match your
            imagination, your curiosity, and the kind of adventures you never want
            to end.
          </p>
          <form onSubmit={onSearch} className="mt-6 flex flex-col gap-2 sm:flex-row">
            <label htmlFor="home-search" className="sr-only">
              Describe the story you are craving
            </label>
            <input
              id="home-search"
              className="input flex-1"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="A clever protagonist, mysterious magic, academy setting…"
            />
            <button type="submit" className="btn-primary">
              Discover
            </button>
          </form>
          <p className="mt-2 text-xs text-faint">
            Sign-in required for personalized search; browsing the catalog is guest-friendly.
          </p>
        </div>

        <aside className="card-flat p-6">
          <p className="eyebrow">How the guide works</p>
          <ol className="mt-4 space-y-4">
            <li className="flex gap-3">
              <span className="font-editorial text-lg text-accent">01</span>
              <div>
                <h2 className="font-semibold text-ink">Describe the mood</h2>
                <p className="mt-0.5 text-sm text-muted">
                  Tell us what you want: a setting, a theme, a kind of protagonist, or a feeling.
                </p>
              </div>
            </li>
            <li className="flex gap-3">
              <span className="font-editorial text-lg text-accent">02</span>
              <div>
                <h2 className="font-semibold text-ink">Read the evidence</h2>
                <p className="mt-0.5 text-sm text-muted">
                  Results explain why they match, including catalog metadata and any available
                  source evidence.
                </p>
              </div>
            </li>
            <li className="flex gap-3">
              <span className="font-editorial text-lg text-accent">03</span>
              <div>
                <h2 className="font-semibold text-ink">Keep track</h2>
                <p className="mt-0.5 text-sm text-muted">
                  Add books to your library and track status, rating, chapters, and notes.
                </p>
              </div>
            </li>
          </ol>
          <div className="mt-6 rounded-lg border border-soft bg-surface-2 p-4">
            <p className="text-sm text-muted">
              Built for readers who want more than a generic pick: a conversation with the
              catalog, not a lottery.
            </p>
            <p className="mt-1 text-xs text-faint">Editorial note</p>
          </div>
        </aside>
      </section>

      <section>
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="eyebrow">Browse</p>
            <h2 className="mt-1 font-editorial text-2xl text-ink">Find a lane</h2>
          </div>
          <Link href="/discover" className="link-accent text-sm">
            All discoveries
          </Link>
        </div>
        <p className="lede mt-1 text-sm">Pick a genre to browse matching titles in Discover.</p>
        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {GENRE_TILES.map((tile) => (
            <Link
              key={tile.genre}
              href={`/discover?genre=${encodeURIComponent(tile.genre)}`}
              className="group rounded-xl border border-soft bg-surface p-4 transition hover:border-[var(--border-strong)] hover:bg-surface-2"
            >
              <p className="font-editorial text-lg text-ink group-hover:text-accent">{tile.label}</p>
              <p className="mt-1 text-sm text-muted">{tile.blurb}</p>
            </Link>
          ))}
        </div>
      </section>

      <section>
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="eyebrow">From the catalog</p>
            <h2 className="mt-1 font-editorial text-2xl text-ink">Featured &amp; recently added</h2>
          </div>
          <Link href="/discover" className="link-accent text-sm">
            Browse all
          </Link>
        </div>
        <p className="lede mt-1 text-sm">
          A glimpse of the stories waiting in the NovelNexus catalog.
        </p>
        <div className="mt-5">
          {!apiConfigured ? (
            <Notice>
              Catalog previews are unavailable until the backend API is configured. Set
              NEXT_PUBLIC_API_URL and redeploy the frontend to enable featured books.
            </Notice>
          ) : error ? (
            <ErrorAlert message={error} />
          ) : featured === null ? (
            <LoadingBar label="Loading the catalog…" />
          ) : featured.length === 0 ? (
            <EmptyState
              title="The catalog is waiting for its first story"
              detail="Add a book from Discover to start building your reading universe."
            />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {featured.map((book) => (
                <BookCard key={book.id} book={book} />
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}