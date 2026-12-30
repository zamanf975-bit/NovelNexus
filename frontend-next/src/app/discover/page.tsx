"use client";

import { Suspense, useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { RecommendationCard } from "@/components/recommendation-card";
import { SupabaseRecommendationCard } from "@/components/supabase-recommendation-card";
import { EmptyState, ErrorAlert, LoadingBlock, LoadingBar, Notice } from "@/components/states";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { splitListInput } from "@/lib/cover";
import { friendlyError } from "@/lib/errors";
import {
  type RecommendationMode,
  type ScoredBook,
} from "@/lib/recommendations";
import {
  GENRE_OPTIONS,
  LENGTH_OPTIONS,
  PACING_OPTIONS,
  READING_STATUSES,
  THEME_OPTIONS,
  TONE_OPTIONS,
  type Book,
  type BookCreateRequest,
  type LengthCategory,
  type Pacing,
  type ReadingStatus,
  type Recommendation,
  type RecommendationSearchResponse,
} from "@/lib/types";

const ALL_GENRES = "All genres";
const ALL_THEMES = "All themes";
const ALL_TONE = "Any tone";
const ALL_PACING = "Any pacing";
const ALL_LENGTH = "Any length";

const MODE_LABELS: Record<RecommendationSearchResponse["mode"], string> = {
  agentic: "AI-assisted discovery with verified catalog evidence.",
  semantic: "Your Search Results.",
  deterministic_fallback:
    "Deterministic results ranked from your saved preferences and catalog metadata.",
  live_research: "Live research results (catalog plus external sources).",
};

function matchesBookFilters(
  book: Book | null,
  genre: string,
  theme: string,
  tone: string,
  pacing: string,
  length: string,
): boolean {
  if (!book) return !genre && !theme && !tone && !pacing && !length;
  return (
    (!genre || book.genres.some((name) => name.toLowerCase() === genre.toLowerCase())) &&
    (!theme || book.themes.some((name) => name.toLowerCase() === theme.toLowerCase())) &&
    (!tone || (book.tone ?? "").toLowerCase() === tone.toLowerCase()) &&
    (!pacing || book.pacing === pacing) &&
    (!length || book.length_category === length)
  );
}

function DiscoverInner() {
  const searchParams = useSearchParams();
  const { user, token, status } = useAuth();

  const initialGenre = searchParams.get("genre") ?? ALL_GENRES;
  const initialSearch = searchParams.get("search") ?? "";

  // Natural-language recommendation search
  const [nlQuery, setNlQuery] = useState(initialSearch);
  const [nlLimit, setNlLimit] = useState(10);
  const [nlBusy, setNlBusy] = useState(false);
  const [nlError, setNlError] = useState<string | null>(null);
  const [nlResult, setNlResult] = useState<RecommendationSearchResponse | null>(null);
  const [nlTone, setNlTone] = useState<string>(ALL_TONE);
  const [nlPacing, setNlPacing] = useState<string>(ALL_PACING);
  const [nlLength, setNlLength] = useState<string>(ALL_LENGTH);
  const [nlGenre, setNlGenre] = useState<string>(ALL_GENRES);
  const [nlTheme, setNlTheme] = useState<string>(ALL_THEMES);
  const [nlStage, setNlStage] = useState<string | null>(null);

  // Personalized recommendations
  const [personalized, setPersonalized] = useState<Recommendation[] | null>(null);
  const [personalizedError, setPersonalizedError] = useState<string | null>(null);

  // Catalog / recommendation demo (Supabase, read-only)
  const [catalog, setCatalog] = useState<ScoredBook[] | null>(null);
  const [catalogMode, setCatalogMode] = useState<RecommendationMode>("browse");
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [catalogNotice, setCatalogNotice] = useState<string | null>(null);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [catalogQuery, setCatalogQuery] = useState(searchParams.get("q") ?? "");
  const [catalogLimit, setCatalogLimit] = useState(10);
  const [catalogGenre, setCatalogGenre] = useState(
    (GENRE_OPTIONS as readonly string[]).includes(initialGenre) || initialGenre === ALL_GENRES
      ? initialGenre
      : ALL_GENRES,
  );
  const [catalogTheme, setCatalogTheme] = useState<string>(ALL_THEMES);
  const rawTone = searchParams.get("tone");
  const rawPacing = searchParams.get("pacing");
  const rawLength = searchParams.get("length");
  const initialTone =
    rawTone && (TONE_OPTIONS as readonly string[]).includes(rawTone) ? rawTone : ALL_TONE;
  const initialPacing =
    rawPacing && (PACING_OPTIONS as readonly string[]).includes(rawPacing) ? rawPacing : ALL_PACING;
  const initialLength =
    rawLength && (LENGTH_OPTIONS as readonly string[]).includes(rawLength) ? rawLength : ALL_LENGTH;
  const [catalogTone, setCatalogTone] = useState<string>(initialTone);
  const [catalogPacing, setCatalogPacing] = useState<string>(initialPacing);
  const [catalogLength, setCatalogLength] = useState<string>(initialLength);
  const [catalogStage, setCatalogStage] = useState<string | null>(null);

  const loadCatalog = useCallback(
    async (
      q: string,
      genre: string,
      theme: string,
      tone: string,
      pacing: string,
      length: string,
    ) => {
      setCatalogLoading(true);
      setCatalogError(null);
      setCatalogNotice(null);
      setCatalogStage("Searching the catalog…");
      try {
        const authToken = token ?? undefined;
        // Build a unified query from text + structured filters
        const parts = [q.trim()];
        if (genre !== ALL_GENRES) parts.push(genre);
        if (theme !== ALL_THEMES) parts.push(theme);
        if (tone !== ALL_TONE) parts.push(tone);
        if (pacing !== ALL_PACING) parts.push(pacing);
        if (length !== ALL_LENGTH) parts.push(length);
        const query = parts.filter(Boolean).join(" ").trim();

        if (authToken && query) {
          // Authenticated: use backend personalized search (applies exclusions)
          const res = await api.searchRecommendations({ query, limit: catalogLimit }, authToken);
          const mapped: ScoredBook[] = (res.recommendations ?? [])
            .filter((r) => r.book)
            .map((r) => ({
              book: r.book as Book,
              score: r.score,
              reasons: (r.explanation || "").split(". ").filter(Boolean),
              matchedGenres: r.matching_genres ?? [],
              matchedThemes: r.matching_evidence ?? [],
            }));
           const potentialMapped: ScoredBook[] = ((res as any).potential_matches ?? [])
             .filter((r: any) => r.book)
             .map((r: any) => ({
               book: r.book as Book,
               score: r.score,
               reasons: ["POTENTIAL (mechanics not verified)", ...(r.explanation || "").split(". ").filter(Boolean)],
               matchedGenres: r.matching_genres ?? [],
               matchedThemes: r.matching_evidence ?? [],
             }));
           setCatalog([...mapped, ...potentialMapped]);
           setCatalogMode(res.mode as RecommendationMode);
           setCatalogNotice(
             mapped.length > 0
               ? `Verified · ${mapped.length} shown` + (potentialMapped.length > 0 ? ` · Potential · ${potentialMapped.length}` : "")
               : potentialMapped.length > 0
               ? `No verified matches. Potential · ${potentialMapped.length} shown`
               : "No matches",
           );
           setCatalogError(null);
          } else {
            // Guest or browse: use backend catalog endpoint. When a query
            // is present, use unified search ranking with verified/potential
            # tiers and explanations. Otherwise return plain catalog browse.
            const q = query || undefined;
            if (q) {
              const enriched = await api.searchBooks({
                q,
                genre: genre !== ALL_GENRES ? genre : undefined,
                limit: catalogLimit,
              });
              const verified: ScoredBook[] = enriched.recommendations.map((r) => ({
                book: r.book,
                score: r.score,
                reasons: (r.explanation || "").split(". ").filter(Boolean),
                matchedGenres: r.matching_genres ?? [],
                matchedThemes: r.matching_evidence ?? [],
              }));
              const potential: ScoredBook[] = (enriched.potential_matches ?? []).map((r) => ({
                book: r.book,
                score: r.score,
                reasons: [
                  "POTENTIAL (mechanics not verified)",
                  ...(r.explanation || "").split(". ").filter(Boolean),
                ],
                matchedGenres: r.matching_genres ?? [],
                matchedThemes: r.matching_evidence ?? [],
              }));
              setCatalog([...verified, ...potential]);
              setCatalogMode("semantic" as RecommendationMode);
              setCatalogNotice(
                verified.length > 0
                  ? `Recommendations · ${verified.length} verified` + (potential.length > 0 ? ` · ${potential.length} potential` : "")
                  : potential.length > 0
                  ? `No verified matches · ${potential.length} potential`
                  : "No matches",
              );
              setCatalogError(null);
            } else {
              const books = await api.listBooks({
                q: undefined,
                genre: genre !== ALL_GENRES ? genre : undefined,
                limit: 50,
                sort: "asc",
              });
              const mapped: ScoredBook[] = books.map((b) => ({
                book: b,
                score: 0,
                reasons: [],
                matchedGenres: b.genres,
                matchedThemes: b.themes,
              }));
              setCatalog(mapped);
              setCatalogMode("deterministic_fallback" as RecommendationMode);
              setCatalogNotice(`Catalog · ${mapped.length} shown`);
              setCatalogError(null);
            }
      } catch (err) {
        setCatalog([]);
        setCatalogMode("browse");
        setCatalogError(friendlyError(err));
        setCatalogNotice(null);
      } finally {
        setCatalogLoading(false);
        setCatalogStage(null);
      }
    },
    [token, catalogLimit],
  );

  useEffect(() => {
    void loadCatalog(catalogQuery, catalogGenre, catalogTheme, catalogTone, catalogPacing, catalogLength);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadCatalog]);

  useEffect(() => {
    if (status !== "authenticated" || !token) return;
    let cancelled = false;
    (async () => {
      try {
        const result = await api.personalizedRecommendations(4, token);
        if (!cancelled) {
          setPersonalized(result ?? []);
          setPersonalizedError(null);
        }
      } catch (err) {
        if (!cancelled) setPersonalizedError(friendlyError(err));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [status, token]);

  const runNlSearch = useCallback(
    async (
      query: string,
      limit: number,
      genre: string = nlGenre,
      theme: string = nlTheme,
      tone: string = nlTone,
      pacing: string = nlPacing,
      length: string = nlLength,
    ) => {
      setNlBusy(true);
      setNlError(null);
      setNlStage("Searching the catalog…");
      try {
        const authToken = token ?? undefined;
        let result: RecommendationSearchResponse;
        if (authToken) {
          // Authenticated: use backend personalized search (applies exclusions)
          result = await api.searchRecommendations(
            {
              query: query.trim(),
              limit,
              genre_filter: genre !== ALL_GENRES ? genre : undefined,
              theme_filter: theme !== ALL_THEMES ? theme : undefined,
              tone_filter: tone !== ALL_TONE ? tone : undefined,
              pacing_filter: pacing !== ALL_PACING ? pacing : undefined,
              length_filter: length !== ALL_LENGTH ? length : undefined,
            },
            authToken,
          );
        } else {
          // Guest: use public catalog search endpoint with unified ranking
          const enriched = await api.searchBooks({
            q: query.trim(),
            genre: genre !== ALL_GENRES ? genre : undefined,
            limit,
          });
          result = {
            recommendations: enriched.recommendations.map((r) => ({
              book: r.book,
              score: r.score,
              explanation: r.explanation,
              matching_preferences: r.matching_preferences,
              matching_genres: r.matching_genres,
              matching_evidence: r.matching_evidence,
              external_book: null,
              source_reference: null,
              analyst_rank: null,
              evaluation: null,
              evidence_confidence: null,
              relevance_score: null,
            })),
            potential_matches: enriched.potential_matches?.map((r) => ({
              book: r.book,
              score: r.score,
              explanation: r.explanation,
              matching_preferences: r.matching_preferences,
              matching_genres: r.matching_genres,
              matching_evidence: r.matching_evidence,
              external_book: null,
              source_reference: null,
              analyst_rank: null,
              evaluation: null,
              evidence_confidence: null,
              relevance_score: null,
            })),
            mode: (enriched.mode as RecommendationMode) ?? "deterministic_fallback",
            message: enriched.message ?? null,
            research_status: null,
          };
        }
        setNlStage("Matching your preferences and filters…");
        setNlResult(result);
      } catch (err) {
        setNlResult(null);
        setNlError(friendlyError(err));
      } finally {
        setNlBusy(false);
        setNlStage(null);
      }
    },
    [token, nlGenre, nlTheme, nlTone, nlPacing, nlLength],
  );

  function onCatalogGenreChange(value: string) {
    setCatalogGenre(value);
    void loadCatalog(catalogQuery, value, catalogTheme, catalogTone, catalogPacing, catalogLength);
  }

  function onCatalogThemeChange(value: string) {
    setCatalogTheme(value);
    void loadCatalog(catalogQuery, catalogGenre, value, catalogTone, catalogPacing, catalogLength);
  }

  function onCatalogToneChange(value: string) {
    setCatalogTone(value);
    void loadCatalog(catalogQuery, catalogGenre, catalogTheme, value, catalogPacing, catalogLength);
  }

  function onCatalogPacingChange(value: string) {
    setCatalogPacing(value);
    void loadCatalog(catalogQuery, catalogGenre, catalogTheme, catalogTone, value, catalogLength);
  }

  function onCatalogLengthChange(value: string) {
    setCatalogLength(value);
    void loadCatalog(catalogQuery, catalogGenre, catalogTheme, catalogTone, catalogPacing, value);
  }

  function resetCatalogFilters() {
    setCatalogQuery("");
    setCatalogGenre(ALL_GENRES);
    setCatalogTheme(ALL_THEMES);
    setCatalogTone(ALL_TONE);
    setCatalogPacing(ALL_PACING);
    setCatalogLength(ALL_LENGTH);
    void loadCatalog("", ALL_GENRES, ALL_THEMES, ALL_TONE, ALL_PACING, ALL_LENGTH);
  }

  function clearNlFilters() {
    setNlGenre(ALL_GENRES);
    setNlTheme(ALL_THEMES);
    setNlTone(ALL_TONE);
    setNlPacing(ALL_PACING);
    setNlLength(ALL_LENGTH);
    void runNlSearch(
      nlQuery,
      nlLimit,
      ALL_GENRES,
      ALL_THEMES,
      ALL_TONE,
      ALL_PACING,
      ALL_LENGTH,
    );
  }

  // Home-page search deep link: run once when signed in.
  const autoRan = useRef(false);
  useEffect(() => {
    if (autoRan.current || status !== "authenticated" || !initialSearch.trim()) return;
    autoRan.current = true;
    void runNlSearch(initialSearch, 10);
  }, [status, initialSearch, runNlSearch]);

  function onNlSubmit(e: FormEvent) {
    e.preventDefault();
    if (!nlQuery.trim()) {
      setNlError("Describe the kind of novel you want to find.");
      return;
    }
    void runNlSearch(nlQuery, nlLimit);
  }

  function onCatalogSubmit(e: FormEvent) {
    e.preventDefault();
    void loadCatalog(
      catalogQuery,
      catalogGenre,
      catalogTheme,
      catalogTone,
      catalogPacing,
      catalogLength,
    );
  }

  const nlFiltersActive =
    nlGenre !== ALL_GENRES ||
    nlTheme !== ALL_THEMES ||
    nlTone !== ALL_TONE ||
    nlPacing !== ALL_PACING ||
    nlLength !== ALL_LENGTH;
  const catalogFiltersActive =
    catalogGenre !== ALL_GENRES ||
    catalogTheme !== ALL_THEMES ||
    catalogTone !== ALL_TONE ||
    catalogPacing !== ALL_PACING ||
    catalogLength !== ALL_LENGTH;

  return (
    <div className="space-y-12">
      <header>
        <p className="eyebrow">Recommendation desk</p>
        <h1 className="mt-1 font-editorial text-3xl text-ink sm:text-4xl">Discover</h1>
        <p className="lede mt-1">
          Describe the story you want, browse personalized picks, or explore the full catalog.
        </p>
        {status === "anonymous" ? (
          <p className="mt-2 text-sm text-muted">
            You&apos;re browsing as a guest.{" "}
            <Link href="/login" className="link-accent">
              Sign in
            </Link>{" "}
            to search by description, import books, and save to your library.
          </p>
        ) : null}
      </header>

      {/* Natural-language search */}
      <section aria-labelledby="nl-search-heading">
        <h2 id="nl-search-heading" className="font-editorial text-2xl text-ink">
          Find a novel by description
        </h2>
        <p className="mt-1 text-sm text-muted">
          Search uses catalog descriptions and metadata; it does not use chapter text.
        </p>
        <form onSubmit={onNlSubmit} className="mt-3 space-y-3">
          <label htmlFor="nl-query" className="text-xs font-medium text-muted">
            What would you like to read?
          </label>
          <textarea
            id="nl-query"
            className="input min-h-24"
            maxLength={1000}
            value={nlQuery}
            onChange={(e) => setNlQuery(e.target.value)}
            placeholder="For example: a hopeful progression fantasy with found family and a clever protagonist"
          />
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label htmlFor="nl-limit" className="mb-1 block text-xs font-medium text-muted">
                Number of recommendations
              </label>
              <select
                id="nl-limit"
                className="input"
                value={nlLimit}
                onChange={(e) => setNlLimit(Number(e.target.value))}
              >
                {[4, 6, 8, 10, 12].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="nl-genre" className="mb-1 block text-xs font-medium text-muted">
                Genre
              </label>
              <select
                id="nl-genre"
                className="input"
                value={nlGenre}
                onChange={(e) => setNlGenre(e.target.value)}
              >
                <option value={ALL_GENRES}>{ALL_GENRES}</option>
                {GENRE_OPTIONS.map((genre) => (
                  <option key={genre} value={genre}>
                    {genre}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="nl-theme" className="mb-1 block text-xs font-medium text-muted">
                Theme
              </label>
              <select
                id="nl-theme"
                className="input"
                value={nlTheme}
                onChange={(e) => setNlTheme(e.target.value)}
              >
                <option value={ALL_THEMES}>{ALL_THEMES}</option>
                {THEME_OPTIONS.map((theme) => (
                  <option key={theme} value={theme}>
                    {theme}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="nl-tone" className="mb-1 block text-xs font-medium text-muted">
                Tone
              </label>
              <select
                id="nl-tone"
                className="input"
                value={nlTone}
                onChange={(e) => setNlTone(e.target.value)}
              >
                <option value={ALL_TONE}>{ALL_TONE}</option>
                {TONE_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
                </select>
            </div>
            <div>
              <label htmlFor="nl-pacing" className="mb-1 block text-xs font-medium text-muted">
                Pacing
              </label>
              <select
                id="nl-pacing"
                className="input"
                value={nlPacing}
                onChange={(e) => setNlPacing(e.target.value)}
              >
                <option value={ALL_PACING}>{ALL_PACING}</option>
                {PACING_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
                </select>
            </div>
            <div>
              <label htmlFor="nl-length" className="mb-1 block text-xs font-medium text-muted">
                Length
              </label>
              <select
                id="nl-length"
                className="input"
                value={nlLength}
                onChange={(e) => setNlLength(e.target.value)}
              >
                <option value={ALL_LENGTH}>{ALL_LENGTH}</option>
                {LENGTH_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
                </select>
            </div>
            <div className="flex items-end sm:col-span-2 lg:col-span-1">
              <button type="submit" className="btn-primary w-full" disabled={nlBusy}>
                {nlBusy ? "Searching the catalog…" : "Search novels"}
              </button>
            </div>
          </div>
        </form>

        {nlBusy ? (
          <LoadingBar label={nlStage ?? "Searching the catalog and building recommendations…"} />
        ) : null}
        {nlError ? (
          <div className="mt-3 space-y-2">
            <ErrorAlert message={nlError} />
            <button
              type="button"
              className="btn-ghost"
              onClick={() => void runNlSearch(nlQuery, nlLimit)}
              disabled={nlBusy || !nlQuery.trim()}
            >
              Try again
            </button>
          </div>
        ) : null}
        {nlResult && !nlBusy ? (
          <div className="mt-4 space-y-3">
            <Notice>
              {MODE_LABELS[nlResult.mode]}
              {nlResult.research_status ? ` Research status: ${nlResult.research_status}.` : ""}
              {nlResult.message ? ` ${nlResult.message}` : ""}
            </Notice>
            {nlFiltersActive ? (
              <Notice>
                Filters applied to the returned results: Genre: {nlGenre} · Theme: {nlTheme} · Tone:{" "}
                {nlTone} · Pacing: {nlPacing} · Length: {nlLength}
              </Notice>
            ) : null}
            {nlResult.recommendations.length === 0 && (!nlResult.potential_matches || nlResult.potential_matches.length === 0) ? (
              nlFiltersActive ? (
                <EmptyState
                  title="No matches with these filters"
                  detail="Try removing a filter or broadening your description."
                  action={
                    <button type="button" className="btn-ghost" onClick={clearNlFilters}>
                      Clear filters
                    </button>
                  }
                />
              ) : (
                <EmptyState
                  title="No matches found"
                  detail="Try describing a different kind of story or adjusting your preferences."
                />
              )
            ) : (
              <>
                {nlResult.recommendations.map((rec, i) => (
                  <RecommendationCard key={`v-${i}`} recommendation={rec} />
                ))}
                {(nlResult.potential_matches ?? []).map((rec, i) => (
                  <RecommendationCard key={`p-${i}`} recommendation={rec} />
                ))}
              </>
            )}
          </div>
        ) : null}
      </section>

      {/* Personalized recommendations */}
      {user ? (
        <section aria-labelledby="personalized-heading">
          <h2 id="personalized-heading" className="font-editorial text-2xl text-ink">
            Personalized recommendations
          </h2>
          <p className="mt-1 text-sm text-muted">
            Ranked from your saved preferences and structured catalog details. Books
            already in your library are excluded.
          </p>
          <div className="mt-3">
            {personalizedError ? (
              <ErrorAlert message={personalizedError} />
            ) : personalized === null ? (
              <LoadingBlock label="Loading your recommendations…" />
            ) : personalized.length === 0 ? (
              <Notice>
                No matches yet. Add preferred genres or reading preferences to your
                profile, and add matching metadata or descriptions to catalog books.
              </Notice>
            ) : (
              <div className="space-y-3">
                {personalized.map((rec, i) => (
                  <RecommendationCard key={i} recommendation={rec} />
                ))}
              </div>
            )}
          </div>
        </section>
      ) : null}

      {/* Recommendation demo */}
      <section aria-labelledby="catalog-heading">
        <h2 id="catalog-heading" className="font-editorial text-2xl text-ink">
          Recommendation demo
        </h2>
        <p className="mt-1 text-sm text-muted">
          Describe what you want or choose genre, theme, tone, pacing, and length. Results are
          ranked by the backend using catalog metadata, structured evidence, and semantic
          similarity. Read-only; no writes are performed.
        </p>
        <div className="mt-3">
          <Notice>
            Public read-only demo. No writes are performed. Library exclusion applies only when a
            signed-in Supabase session with a mapped account is available.
          </Notice>
        </div>
        <form onSubmit={onCatalogSubmit} className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="sm:col-span-2 lg:col-span-2">
            <label htmlFor="catalog-q" className="mb-1 block text-xs font-medium text-muted">
              Describe or search for a book
            </label>
            <input
              id="catalog-q"
              className="input"
              value={catalogQuery}
              onChange={(e) => setCatalogQuery(e.target.value)}
              placeholder="A hopeful academy story with found family"
            />
          </div>
          <div>
            <label htmlFor="catalog-genre" className="mb-1 block text-xs font-medium text-muted">
              Genre
            </label>
            <select
              id="catalog-genre"
              className="input"
              value={catalogGenre}
              onChange={(e) => onCatalogGenreChange(e.target.value)}
            >
              <option value={ALL_GENRES}>{ALL_GENRES}</option>
              {GENRE_OPTIONS.map((genre) => (
                <option key={genre} value={genre}>
                  {genre}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="catalog-limit" className="mb-1 block text-xs font-medium text-muted">
              Number of results
            </label>
            <select
              id="catalog-limit"
              className="input"
              value={catalogLimit}
              onChange={(e) => setCatalogLimit(Number(e.target.value))}
            >
              {[4, 6, 8, 10].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="catalog-theme" className="mb-1 block text-xs font-medium text-muted">
              Theme
            </label>
            <select
              id="catalog-theme"
              className="input"
              value={catalogTheme}
              onChange={(e) => onCatalogThemeChange(e.target.value)}
            >
              <option value={ALL_THEMES}>{ALL_THEMES}</option>
              {THEME_OPTIONS.map((theme) => (
                <option key={theme} value={theme}>
                  {theme}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="catalog-tone" className="mb-1 block text-xs font-medium text-muted">
              Tone
            </label>
            <select
              id="catalog-tone"
              className="input"
              value={catalogTone}
              onChange={(e) => onCatalogToneChange(e.target.value)}
            >
              <option value={ALL_TONE}>{ALL_TONE}</option>
              {TONE_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="catalog-pacing" className="mb-1 block text-xs font-medium text-muted">
              Pacing
            </label>
            <select
              id="catalog-pacing"
              className="input"
              value={catalogPacing}
              onChange={(e) => onCatalogPacingChange(e.target.value)}
            >
              <option value={ALL_PACING}>{ALL_PACING}</option>
              {PACING_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="catalog-length" className="mb-1 block text-xs font-medium text-muted">
              Length
            </label>
            <select
              id="catalog-length"
              className="input"
              value={catalogLength}
              onChange={(e) => onCatalogLengthChange(e.target.value)}
            >
              <option value={ALL_LENGTH}>{ALL_LENGTH}</option>
              {LENGTH_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </div>
          <div className="flex justify-end sm:col-span-2 lg:col-span-4">
            <button type="submit" className="btn-ghost">
              Find books
            </button>
          </div>
        </form>

        <div className="mt-4">
          {catalogLoading || catalog === null ? (
            <LoadingBar label={catalogStage ?? "Loading recommendations…"} />
          ) : catalogError ? (
            <div className="space-y-2">
              <ErrorAlert message={catalogError} />
              <button
                type="button"
                className="btn-ghost"
                onClick={() =>
                  void loadCatalog(
                    catalogQuery,
                    catalogGenre,
                    catalogTheme,
                    catalogTone,
                    catalogPacing,
                    catalogLength,
                  )
                }
              >
                Try again
              </button>
            </div>
          ) : catalog.length === 0 ? (
            <EmptyState
              title="No books found"
              detail="Try a different description or remove a filter."
              action={
                catalogFiltersActive ? (
                  <button type="button" className="btn-ghost" onClick={resetCatalogFilters}>
                    Clear filters
                  </button>
                ) : undefined
              }
            />
          ) : (
            <>
              {catalogNotice ? (
                <div className="mb-3">
                  <Notice>{catalogNotice}</Notice>
                </div>
              ) : null}
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium text-muted">
                  {catalogMode === "browse" ? "Catalog" : "Recommendations"} · {catalog.length} shown
                </p>
                {catalogFiltersActive ? (
                  <p className="text-xs text-faint">
                    Filters: {catalogGenre !== ALL_GENRES ? catalogGenre : "all genres"} ·{" "}
                    {catalogTheme !== ALL_THEMES ? catalogTheme : "all themes"} ·{" "}
                    {catalogTone !== ALL_TONE ? catalogTone : "any tone"} ·{" "}
                    {catalogPacing !== ALL_PACING ? catalogPacing : "any pacing"} ·{" "}
                    {catalogLength !== ALL_LENGTH ? catalogLength : "any length"}
                  </p>
                ) : null}
              </div>
              <div className="flex flex-col gap-4">
                {catalog.map((item, index) => (
                  <SupabaseRecommendationCard
                    key={item.book.id}
                    item={item}
                    rank={index + 1}
                    mode={catalogMode}
                  />
                ))}
              </div>
            </>
          )}
        </div>
      </section>

      {/* Add / import (authenticated, mirrors Streamlit Discover) */}
      {user && token ? (
        <section className="grid gap-6 lg:grid-cols-2">
          <ImportRoyalRoad
            token={token}
            onImported={() =>
              void loadCatalog(
                catalogQuery,
                catalogGenre,
                catalogTheme,
                catalogTone,
                catalogPacing,
                catalogLength,
              )
            }
          />
          <AddBookForm
            token={token}
            onAdded={() =>
              void loadCatalog(
                catalogQuery,
                catalogGenre,
                catalogTheme,
                catalogTone,
                catalogPacing,
                catalogLength,
              )
            }
          />
        </section>
      ) : null}
    </div>
  );
}

export default function DiscoverPage() {
  return (
    <Suspense fallback={<LoadingBlock label="Opening Discover…" />}>
      <DiscoverInner />
    </Suspense>
  );
}

function ImportRoyalRoad({ token, onImported }: { token: string; onImported: () => void }) {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!url.trim()) {
      setError("Enter a Royal Road URL.");
      return;
    }
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      const book = await api.importRoyalRoad({ url: url.trim() }, token);
      setDone(`Successfully imported: ${book.title}`);
      setUrl("");
      onImported();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="card-flat p-4">
      <h3 className="font-editorial text-lg text-ink">Import from Royal Road</h3>
      <p className="mt-1 text-sm text-muted">
        Paste a Royal Road fiction URL to retrieve its book information.
      </p>
      <label htmlFor="rr-url" className="mt-3 block text-xs font-medium text-muted">
        Royal Road fiction URL
      </label>
      <input
        id="rr-url"
        className="input mt-1"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        placeholder="https://www.royalroad.com/fiction/12345/example-fiction"
      />
      <button type="submit" className="btn-primary mt-3" disabled={busy}>
        {busy ? "Fetching book information…" : "Import Book"}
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

function AddBookForm({ token, onAdded }: { token: string; onAdded: () => void }) {
  const [title, setTitle] = useState("");
  const [author, setAuthor] = useState("");
  const [description, setDescription] = useState("");
  const [coverUrl, setCoverUrl] = useState("");
  const [genres, setGenres] = useState("");
  const [themes, setThemes] = useState("");
  const [tags, setTags] = useState("");
  const [tone, setTone] = useState<string>("Not specified");
  const [customTone, setCustomTone] = useState("");
  const [pacing, setPacing] = useState<string>("Not specified");
  const [length, setLength] = useState<string>("Not specified");
  const [status, setBookStatus] = useState<ReadingStatus>("Want to Read");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!title.trim()) {
      setError("Book title is required.");
      return;
    }
    const payload: BookCreateRequest = {
      title: title.trim(),
      author: author.trim() || null,
      description: description.trim() || null,
      source: "manual",
      external_id: null,
      cover_url: coverUrl.trim() || null,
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
      status,
    };
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      const book = await api.createBook(payload, token);
      setDone(`Book added successfully: ${book.title}`);
      setTitle("");
      setAuthor("");
      setDescription("");
      setCoverUrl("");
      setGenres("");
      setThemes("");
      setTags("");
      onAdded();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="card-flat p-4">
      <h3 className="font-editorial text-lg text-ink">Add a new book</h3>
      <div className="mt-3 space-y-3">
        <div>
          <label htmlFor="add-title" className="text-xs font-medium text-muted">Book title *</label>
          <input id="add-title" className="input mt-1" value={title} onChange={(e) => setTitle(e.target.value)} />
        </div>
        <div>
          <label htmlFor="add-author" className="text-xs font-medium text-muted">Author</label>
          <input id="add-author" className="input mt-1" value={author} onChange={(e) => setAuthor(e.target.value)} />
        </div>
        <div>
          <label htmlFor="add-desc" className="text-xs font-medium text-muted">Description</label>
          <textarea id="add-desc" className="input mt-1 min-h-20" value={description} onChange={(e) => setDescription(e.target.value)} />
        </div>
        <div>
          <label htmlFor="add-cover" className="text-xs font-medium text-muted">Cover image URL</label>
          <input id="add-cover" className="input mt-1" value={coverUrl} onChange={(e) => setCoverUrl(e.target.value)} />
        </div>
        <div>
          <label htmlFor="add-genres" className="text-xs font-medium text-muted">
            Genres (comma separated; e.g. {GENRE_OPTIONS.slice(0, 3).join(", ")})
          </label>
          <input id="add-genres" className="input mt-1" value={genres} onChange={(e) => setGenres(e.target.value)} />
        </div>
        <div>
          <label htmlFor="add-themes" className="text-xs font-medium text-muted">
            Themes (comma separated; e.g. {THEME_OPTIONS.slice(0, 3).join(", ")})
          </label>
          <input id="add-themes" className="input mt-1" value={themes} onChange={(e) => setThemes(e.target.value)} />
        </div>
        <div>
          <label htmlFor="add-tags" className="text-xs font-medium text-muted">Tags (comma separated)</label>
          <input id="add-tags" className="input mt-1" value={tags} onChange={(e) => setTags(e.target.value)} />
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="add-tone" className="text-xs font-medium text-muted">Tone</label>
            <select id="add-tone" className="input mt-1" value={tone} onChange={(e) => setTone(e.target.value)}>
              <option>Not specified</option>
              {TONE_OPTIONS.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
            {tone === "Other" ? (
              <input className="input mt-2" value={customTone} onChange={(e) => setCustomTone(e.target.value)} placeholder="Custom tone" aria-label="Custom tone" />
            ) : null}
          </div>
          <div>
            <label htmlFor="add-pacing" className="text-xs font-medium text-muted">Pacing</label>
            <select id="add-pacing" className="input mt-1" value={pacing} onChange={(e) => setPacing(e.target.value)}>
              <option>Not specified</option>
              {PACING_OPTIONS.map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="add-length" className="text-xs font-medium text-muted">Length</label>
            <select id="add-length" className="input mt-1" value={length} onChange={(e) => setLength(e.target.value)}>
              <option>Not specified</option>
              {LENGTH_OPTIONS.map((l) => (
                <option key={l}>{l}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="add-status" className="text-xs font-medium text-muted">Reading status</label>
            <select id="add-status" className="input mt-1" value={status} onChange={(e) => setBookStatus(e.target.value as ReadingStatus)}>
              {READING_STATUSES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>
        </div>
      </div>
      <button type="submit" className="btn-primary mt-4" disabled={busy}>
        {busy ? "Adding…" : "Add book"}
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
