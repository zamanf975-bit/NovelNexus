import type { SupabaseClient } from "@supabase/supabase-js";
import { getSupabaseBrowserClient } from "./supabase";
import type { Book, LengthCategory, Pacing } from "./types";

export type RecommendationMode = "recommendation" | "filtered" | "browse";

export interface ScoredBook {
  book: Book;
  score: number;
  reasons: string[];
  matchedGenres: string[];
  matchedThemes: string[];
}

export interface RecommendationResult {
  results: ScoredBook[];
  mode: RecommendationMode;
  totalCandidates: number;
}

export class SupabaseDemoError extends Error {
  constructor(
    message: string,
    readonly code: "not-configured" | "query" | "library",
  ) {
    super(message);
    this.name = "SupabaseDemoError";
  }
}

interface BookRow {
  id: number;
  title: string;
  author: string | null;
  description: string | null;
  source: string;
  external_id: string | null;
  cover_url: string | null;
  tone: string | null;
  pacing: string | null;
  length_category: string | null;
  created_at: string;
  updated_at: string;
}

interface GenreLink {
  book_id: number;
  genre_id: number;
}

interface ThemeLink {
  book_id: number;
  theme_id: number;
}

interface TagLink {
  book_id: number;
  tag_id: number;
}

interface NameRow {
  id: number;
  name: string;
}

const BOOK_COLUMNS =
  "id,title,author,description,source,external_id,cover_url,tone,pacing,length_category,created_at,updated_at";

const STOPWORDS = new Set([
  "a",
  "an",
  "the",
  "and",
  "or",
  "of",
  "to",
  "with",
  "for",
  "from",
  "by",
  "at",
  "on",
  "in",
  "as",
  "is",
  "was",
  "are",
  "be",
  "it",
  "this",
  "that",
  "these",
  "those",
  "i",
  "me",
  "my",
  "we",
  "our",
  "you",
  "your",
  "want",
  "wants",
  "recommend",
  "recommendation",
  "story",
  "stories",
  "book",
  "books",
  "novel",
  "novels",
  "good",
  "great",
  "something",
  "anything",
  "kind",
  "kinds",
  "type",
  "find",
  "search",
  "looking",
  "like",
  "similar",
  "please",
]);

function normalize(value: string | null | undefined): string {
  return (value ?? "").toLowerCase();
}

function wordsOf(value: string): Set<string> {
  return new Set(
    value
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, " ")
      .split(/\s+/)
      .filter(Boolean),
  );
}

function tokensFor(query: string): string[] {
  const words = [...wordsOf(query)];
  return [...new Set(words.filter((word) => !STOPWORDS.has(word)))];
}

function countWord(value: string, token: string): number {
  let count = 0;
  for (const word of wordsOf(value)) {
    if (word === token) count += 1;
  }
  return count;
}

function appendUnique(target: string[], value: string): void {
  if (!target.includes(value)) target.push(value);
}

function buildMetaMap<L extends { book_id: number }, K extends keyof L>(
  links: L[],
  namesById: Map<number, string>,
  idKey: K,
): Map<number, string[]> {
  const map = new Map<number, string[]>();
  for (const link of links) {
    const id = link[idKey] as number | undefined;
    if (id == null) continue;
    const name = namesById.get(id);
    if (!name) continue;
    const list = map.get(link.book_id) ?? [];
    appendUnique(list, name);
    map.set(link.book_id, list);
  }
  return map;
}

const PAGE_SIZE = 1000;
const MAX_PAGES = 200;

async function fetchAllRows<T>(
  sb: SupabaseClient,
  table: string,
  columns: string,
  orderBy: string[],
): Promise<T[]> {
  const rows: T[] = [];
  for (let page = 0; page < MAX_PAGES; page += 1) {
    const from = page * PAGE_SIZE;
    const to = from + PAGE_SIZE - 1;
    let query = sb.from(table).select(columns).range(from, to);
    for (const column of orderBy) query = query.order(column);
    const { data, error } = await query;
    if (error) {
      const detail = error.message || error.code || "unknown error";
      throw new SupabaseDemoError(
        `Supabase query failed on "${table}": ${detail}`,
        "query",
      );
    }
    const pageRows = (data ?? []) as T[];
    rows.push(...pageRows);
    if (pageRows.length < PAGE_SIZE) return rows;
  }
  throw new SupabaseDemoError(
    `Supabase query on "${table}" exceeded the pagination safety limit.`,
    "query",
  );
}

async function fetchBooks(sb: SupabaseClient): Promise<BookRow[]> {
  return fetchAllRows<BookRow>(sb, "books", BOOK_COLUMNS, ["id"]);
}

function toBook(
  row: BookRow,
  genres: string[],
  themes: string[],
  tags: string[],
): Book {
  return {
    id: row.id,
    title: row.title,
    author: row.author,
    description: row.description,
    source: row.source,
    external_id: row.external_id,
    cover_url: row.cover_url,
    genres,
    themes,
    tags,
    tone: row.tone,
    pacing: row.pacing as Pacing | null,
    length_category: row.length_category as LengthCategory | null,
    status: null,
    created_at: row.created_at,
    updated_at: row.updated_at,
  };
}

interface ScoreOutcome {
  score: number;
  reasons: string[];
  matchedGenres: string[];
  matchedThemes: string[];
  matchedTokens: number;
}

function scoreBook(
  book: Book,
  tokens: string[],
  genreFilter: string | null,
  themeFilter: string | null,
  toneFilter: string | null,
  pacingFilter: Pacing | null,
  lengthFilter: LengthCategory | null,
): ScoreOutcome {
  let score = 0;
  let matchedTokens = 0;
  const reasons: string[] = [];
  const matchedGenres: string[] = [];
  const matchedThemes: string[] = [];

  const title = normalize(book.title);
  const author = normalize(book.author);
  const description = normalize(book.description);
  const genrePairs = book.genres.map((name) => ({ name, words: wordsOf(normalize(name)) }));
  const themePairs = book.themes.map((name) => ({ name, words: wordsOf(normalize(name)) }));
  const tagPairs = book.tags.map((name) => ({ name, words: wordsOf(normalize(name)) }));
  const metaFields = [
    { label: "Tone", value: book.tone },
    { label: "Pacing", value: book.pacing },
    { label: "Length", value: book.length_category },
  ]
    .filter((field): field is { label: string; value: string } => field.value !== null)
    .map((field) => ({
      label: field.label,
      value: field.value,
      words: wordsOf(normalize(field.value)),
    }));

  for (const token of tokens) {
    let matchedToken = false;
    const titleHits = countWord(title, token);
    if (titleHits > 0) {
      matchedToken = true;
      score += 6 * Math.min(titleHits, 2);
      reasons.push(`Title matches "${token}"${titleHits > 1 ? ` (${titleHits})` : ""}`);
    }
    const authorHits = countWord(author, token);
    if (authorHits > 0) {
      matchedToken = true;
      score += 3 * Math.min(authorHits, 2);
      reasons.push(`Author matches "${token}"`);
    }
    const descriptionHits = countWord(description, token);
    if (descriptionHits > 0) {
      matchedToken = true;
      score += Math.min(descriptionHits, 4);
      reasons.push(`Description mentions "${token}"${descriptionHits > 1 ? ` (${descriptionHits})` : ""}`);
    }
    for (const pair of genrePairs) {
      if (pair.words.has(token) && !matchedGenres.includes(pair.name)) {
        matchedGenres.push(pair.name);
        matchedToken = true;
        score += 5;
        reasons.push(`Genre: ${pair.name}`);
      }
    }
    for (const pair of themePairs) {
      if (pair.words.has(token) && !matchedThemes.includes(pair.name)) {
        matchedThemes.push(pair.name);
        matchedToken = true;
        score += 5;
        reasons.push(`Theme: ${pair.name}`);
      }
    }
    for (const pair of tagPairs) {
      if (pair.words.has(token) && !reasons.includes(`Tag: ${pair.name}`)) {
        matchedToken = true;
        score += 4;
        reasons.push(`Tag: ${pair.name}`);
      }
    }
    for (const field of metaFields) {
      if (field.words.has(token) && !reasons.includes(`${field.label}: ${field.value}`)) {
        matchedToken = true;
        score += 4;
        reasons.push(`${field.label}: ${field.value}`);
      }
    }
    if (matchedToken) matchedTokens += 1;
  }

  if (genreFilter) {
    score += 2;
    reasons.push(`Selected genre: ${genreFilter}`);
    if (!matchedGenres.includes(genreFilter)) matchedGenres.push(genreFilter);
  }
  if (themeFilter) {
    score += 2;
    reasons.push(`Selected theme: ${themeFilter}`);
    if (!matchedThemes.includes(themeFilter)) matchedThemes.push(themeFilter);
  }
  if (toneFilter) {
    score += 2;
    reasons.push(`Selected tone: ${toneFilter}`);
  }
  if (pacingFilter) {
    score += 2;
    reasons.push(`Selected pacing: ${pacingFilter}`);
  }
  if (lengthFilter) {
    score += 2;
    reasons.push(`Selected length: ${lengthFilter}`);
  }

  return {
    score,
    reasons: [...new Set(reasons)],
    matchedGenres: [...new Set(matchedGenres)],
    matchedThemes: [...new Set(matchedThemes)],
    matchedTokens,
  };
}

export interface RecommendationQuery {
  query: string;
  genre: string | null;
  theme: string | null;
  tone?: string | null;
  pacing?: Pacing | null;
  length?: LengthCategory | null;
  excludeBookIds?: Set<number>;
  limit?: number;
}

function matchesMeta(value: string | null, wanted: string | null): boolean {
  return !wanted || (value ?? "").toLowerCase() === wanted.toLowerCase();
}

export async function fetchCatalogRecommendations(
  params: RecommendationQuery & { supabase?: SupabaseClient | null },
): Promise<RecommendationResult> {
  const {
    query,
    genre,
    theme,
    tone = null,
    pacing = null,
    length = null,
    excludeBookIds,
    limit = 12,
    supabase: passed,
  } = params;
  const sb = passed ?? getSupabaseBrowserClient();
  if (!sb) {
    throw new SupabaseDemoError(
      "Supabase is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY, then redeploy.",
      "not-configured",
    );
  }

  const [books, genreLinks, genres, themeLinks, themes, tagLinks, tags] = await Promise.all([
    fetchBooks(sb),
    fetchAllRows<GenreLink>(sb, "book_genres", "book_id, genre_id", ["book_id", "genre_id"]),
    fetchAllRows<NameRow>(sb, "genres", "id, name", ["id"]),
    fetchAllRows<ThemeLink>(sb, "book_themes", "book_id, theme_id", ["book_id", "theme_id"]),
    fetchAllRows<NameRow>(sb, "themes", "id, name", ["id"]),
    fetchAllRows<TagLink>(sb, "book_tags", "book_id, tag_id", ["book_id", "tag_id"]),
    fetchAllRows<NameRow>(sb, "tags", "id, name", ["id"]),
  ]);

  const genreNames = buildMetaMap(
    genreLinks,
    new Map(genres.map((row) => [row.id, row.name])),
    "genre_id",
  );
  const themeNames = buildMetaMap(
    themeLinks,
    new Map(themes.map((row) => [row.id, row.name])),
    "theme_id",
  );
  const tagNames = buildMetaMap(
    tagLinks,
    new Map(tags.map((row) => [row.id, row.name])),
    "tag_id",
  );

  const allBooks = books.map((row) =>
    toBook(
      row,
      genreNames.get(row.id) ?? [],
      themeNames.get(row.id) ?? [],
      tagNames.get(row.id) ?? [],
    ),
  );

  const eligible = allBooks.filter((book) => {
    if (excludeBookIds?.has(book.id)) return false;
    if (genre && !book.genres.some((name) => normalize(name) === normalize(genre))) return false;
    if (theme && !book.themes.some((name) => normalize(name) === normalize(theme))) return false;
    if (tone && !matchesMeta(book.tone, tone)) return false;
    if (pacing && !matchesMeta(book.pacing, pacing)) return false;
    if (length && !matchesMeta(book.length_category, length)) return false;
    return true;
  });

  const tokens = tokensFor(query);
  const hasFilters = Boolean(genre || theme || tone || pacing || length);

  if (tokens.length === 0 && !hasFilters) {
    return {
      results: eligible.slice(0, limit).map((book) => ({
        book,
        score: 0,
        reasons: [],
        matchedGenres: [],
        matchedThemes: [],
      })),
      mode: "browse",
      totalCandidates: eligible.length,
    };
  }

  const scored = eligible.map((book) => ({
    book,
    ...scoreBook(book, tokens, genre, theme, tone, pacing, length),
  }));

  if (tokens.length > 0) {
    const matching = scored.filter((item) => item.matchedTokens > 0);
    if (matching.length === 0) {
      return { results: [], mode: "recommendation", totalCandidates: 0 };
    }
    matching.sort((a, b) => b.score - a.score || a.book.id - b.book.id);
    return {
      results: matching.slice(0, limit),
      mode: "recommendation",
      totalCandidates: matching.length,
    };
  }

  scored.sort((a, b) => b.score - a.score || a.book.id - b.book.id);
  return {
    results: scored.slice(0, limit),
    mode: "filtered",
    totalCandidates: scored.length,
  };
}

export async function fetchExcludedBookIds(sb: SupabaseClient): Promise<Set<number>> {
  const { data: { user }, error: userError } = await sb.auth.getUser();
  if (userError || !user) return new Set();

  // The user_auth_mapping table may not exist in all deployments (the app
  // uses FastAPI JWT auth, not Supabase Auth, for library data). Treat any
  // failure here as "no exclusion" rather than crashing the whole search.
  const { data: mapping, error: mappingError } = await sb
    .from("user_auth_mapping")
    .select("legacy_user_id")
    .eq("supabase_auth_user_id", user.id);
  if (mappingError || !mapping || mapping.length === 0) return new Set();

  const legacyUserId = mapping[0]?.legacy_user_id;
  if (legacyUserId == null) return new Set();

  const { data: entries, error: entriesError } = await sb
    .from("user_library_entries")
    .select("book_id")
    .eq("user_id", legacyUserId);
  if (entriesError) return new Set();
  return new Set((entries ?? []).map((entry) => Number(entry.book_id)));
}

export function friendlySupabaseError(err: unknown): string {
  if (err instanceof SupabaseDemoError) return err.message;
  const message = err instanceof Error ? err.message : String(err);
  const lowered = message.toLowerCase();
  if (lowered.includes("permission denied") || lowered.includes("row-level security") || lowered.includes("rls")) {
    return "Supabase is configured, but the current read policy does not allow this catalog read. No policies were changed.";
  }
  if (lowered.includes("fetch failed") || lowered.includes("network") || lowered.includes("offline")) {
    return "Cannot reach Supabase. Check your connection and try again.";
  }
  return "Could not load recommendations from Supabase. Please try again.";
}