import { API_BASE_URL, isApiConfigured } from "./config";
import { ApiError, extractDetail } from "./errors";
import type {
  Book,
  BookCreateRequest,
  BookUpdateRequest,
  HealthResponse,
  LibraryEntry,
  LibraryEntryCreateRequest,
  LibraryEntryUpdateRequest,
  LoginRequest,
  ProfileResponse,
  ProfileUpdateRequest,
  Recommendation,
  RecommendationSearchRequest,
  RecommendationSearchResponse,
  RegisterRequest,
  RoyalRoadImportRequest,
  TokenResponse,
  UserResponse,
} from "./types";

/** Ordinary requests use a short timeout; recommendation search can be slow. */
export const DEFAULT_TIMEOUT_MS = 15_000;
export const SEARCH_TIMEOUT_MS = 120_000;

export interface ApiDeps {
  baseUrl?: string;
  fetchFn?: typeof fetch;
  getToken?: () => string | null;
}

interface RequestOptions {
  method?: string;
  token?: string | null;
  body?: unknown;
  timeoutMs?: number;
  signal?: AbortSignal;
  query?: Record<string, string | number | undefined | null>;
}

function browserToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem("novelnexus.access_token");
  } catch {
    return null;
  }
}

function buildUrl(baseUrl: string, path: string, query?: RequestOptions["query"]): string {
  const url = `${baseUrl}${path}`;
  if (!query) return url;
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  }
  const qs = params.toString();
  return qs ? `${url}?${qs}` : url;
}

export function createApiClient(deps: ApiDeps = {}) {
  const baseUrl = (deps.baseUrl ?? API_BASE_URL).replace(/\/+$/, "");
  const configured = deps.baseUrl !== undefined ? baseUrl.length > 0 : isApiConfigured();
  const fetchFn: typeof fetch = deps.fetchFn ?? ((...args) => globalThis.fetch(...args));
  const getToken = deps.getToken ?? browserToken;

  async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
    if (!configured) {
      throw new ApiError("NEXT_PUBLIC_API_URL is not configured.", { kind: "not-configured" });
    }
    const timeoutMs = opts.timeoutMs ?? DEFAULT_TIMEOUT_MS;
    const controller = new AbortController();
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, timeoutMs);

    const onExternalAbort = () => controller.abort();
    if (opts.signal) {
      if (opts.signal.aborted) controller.abort();
      else opts.signal.addEventListener("abort", onExternalAbort, { once: true });
    }

    const headers: Record<string, string> = {};
    const token = opts.token !== undefined ? opts.token : getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
    if (opts.body !== undefined) headers["Content-Type"] = "application/json";

    let response: Response;
    try {
      response = await fetchFn(buildUrl(baseUrl, path, opts.query), {
        method: opts.method ?? "GET",
        headers,
        body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
        signal: controller.signal,
      });
    } catch (err) {
      if (timedOut) {
        throw new ApiError("The NovelNexus API took too long to respond.", { kind: "timeout" });
      }
      if (err instanceof DOMException && err.name === "AbortError" && opts.signal?.aborted) {
        throw err; // caller-initiated cancellation (e.g. component unmount)
      }
      throw new ApiError("Cannot connect to NovelNexus API.", { kind: "network" });
    } finally {
      clearTimeout(timer);
      opts.signal?.removeEventListener("abort", onExternalAbort);
    }

    if (response.status === 204) return undefined as T;

    const text = await response.text().catch(() => "");
    let data: unknown = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        if (!response.ok) {
          throw new ApiError(text || `Request failed (${response.status})`, {
            status: response.status,
          });
        }
        throw new ApiError("NovelNexus API returned an invalid response.", {
          status: response.status,
          kind: "parse",
        });
      }
    }

    if (!response.ok) {
      const message = extractDetail(
        data,
        typeof text === "string" && text ? text : `Request failed (${response.status})`,
      );
      throw new ApiError(message, { status: response.status });
    }
    return data as T;
  }

  return {
    request,

    health: (token?: string | null) => request<HealthResponse>("/health", { token }),

    // --- Auth (contract identical to Streamlit api_client.py) ---
    register: (data: RegisterRequest) =>
      request<UserResponse>("/auth/register", { method: "POST", token: null, body: data }),
    login: (data: LoginRequest) =>
      request<TokenResponse>("/auth/login", { method: "POST", token: null, body: data }),
    googleSession: (code: string) =>
      request<TokenResponse>("/auth/google/session", {
        method: "POST",
        token: null,
        body: { code },
      }),
    me: (token: string) => request<UserResponse>("/auth/me", { token }),

    // --- Books ---
    listBooks: (params: { skip?: number; limit?: number; genre?: string; q?: string; sort?: string; token?: string | null } = {}) =>
      request<Book[]>("/books/", {
        token: params.token,
        query: {
          skip: params.skip ?? 0,
          limit: params.limit ?? 50,
          genre: params.genre,
          q: params.q,
          sort: params.sort,
        },
      }),
    searchBooks: (params: { q: string; genre?: string; limit?: number; token?: string | null }) =>
      request<{
        recommendations: Array<{
          book: Book;
          score: number;
          explanation: string;
          matching_preferences: string[];
          matching_genres: string[];
          matching_evidence: string[];
          unmet_requirements: string[];
          is_potential: boolean;
        }>;
        potential_matches: Array<{
          book: Book;
          score: number;
          explanation: string;
          matching_preferences: string[];
          matching_genres: string[];
          matching_evidence: string[];
          unmet_requirements: string[];
          is_potential: boolean;
        }>;
        message: string | null;
        mode: string;
      }>("/books/", {
        token: params.token,
        query: { q: params.q, genre: params.genre, limit: params.limit ?? 10, sort: "asc" },
      }),
    getBook: (bookId: number, token?: string | null) =>
      request<Book>(`/books/${bookId}`, { token }),
    createBook: (data: BookCreateRequest, token?: string | null) =>
      request<Book>("/books/", { method: "POST", token, body: data }),
    updateBook: (bookId: number, data: BookUpdateRequest, token?: string | null) =>
      request<Book>(`/books/${bookId}`, { method: "PATCH", token, body: data }),
    importRoyalRoad: (data: RoyalRoadImportRequest, token?: string | null) =>
      request<Book>("/books/import/royalroad", { method: "POST", token, body: data }),

    // --- Recommendations ---
    personalizedRecommendations: (limit = 10, token?: string | null) =>
      request<Recommendation[]>("/recommendations/", { token, query: { limit } }),
    searchRecommendations: (data: RecommendationSearchRequest, token?: string | null) =>
      request<RecommendationSearchResponse>("/recommendations/search", {
        method: "POST",
        token,
        body: data,
        timeoutMs: SEARCH_TIMEOUT_MS,
      }),

    // --- Library ---
    getLibrary: (token?: string | null) => request<LibraryEntry[]>("/library/", { token }),
    getLibraryEntry: (bookId: number, token?: string | null) =>
      request<LibraryEntry>(`/library/${bookId}`, { token }),
    addToLibrary: (bookId: number, data: LibraryEntryCreateRequest = {}, token?: string | null) =>
      request<LibraryEntry>(`/library/${bookId}`, { method: "POST", token, body: data }),
    updateLibraryEntry: (bookId: number, data: LibraryEntryUpdateRequest, token?: string | null) =>
      request<LibraryEntry>(`/library/${bookId}`, { method: "PATCH", token, body: data }),
    removeFromLibrary: (bookId: number, token?: string | null) =>
      request<void>(`/library/${bookId}`, { method: "DELETE", token }),

    // --- Profile ---
    getProfile: (token?: string | null) => request<ProfileResponse>("/profile/", { token }),
    updateProfile: (data: ProfileUpdateRequest, token?: string | null) =>
      request<ProfileResponse>("/profile/", { method: "PUT", token, body: data }),
  };
}

/** App-wide singleton using env config + the stored bearer token. */
export const api = createApiClient();
export type ApiClient = ReturnType<typeof createApiClient>;
