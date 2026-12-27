import { describe, expect, it, vi } from "vitest";
import { createApiClient } from "../src/lib/api";
import { ApiError } from "../src/lib/errors";

function jsonResponse(status: number, body: unknown): Response {
  return {
    status,
    ok: status >= 200 && status < 300,
    text: async () => (body === undefined ? "" : JSON.stringify(body)),
  } as Response;
}

function makeClient(fetchFn: typeof fetch, token: string | null = null) {
  return createApiClient({
    baseUrl: "https://api.example.test/",
    fetchFn,
    getToken: () => token,
  });
}

describe("api client requests", () => {
  it("builds list-books URL with query params and no auth header for guests", async () => {
    const fetchFn = vi.fn(async () => jsonResponse(200, [])) as unknown as typeof fetch;
    const client = makeClient(fetchFn);
    await client.listBooks({ skip: 0, limit: 4, q: "dawn", genre: "Fantasy", token: null });
    const [url, init] = (fetchFn as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(url).toBe("https://api.example.test/books/?skip=0&limit=4&genre=Fantasy&q=dawn");
    expect(init.headers).not.toHaveProperty("Authorization");
    expect(init.signal).toBeInstanceOf(AbortSignal);
  });

  it("sends bearer token from getToken when present", async () => {
    const fetchFn = vi.fn(async () => jsonResponse(200, [])) as unknown as typeof fetch;
    const client = makeClient(fetchFn, "tok-123");
    await client.getLibrary();
    const [, init] = (fetchFn as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(init.headers["Authorization"]).toBe("Bearer tok-123");
    expect(init.method).toBe("GET");
  });

  it("login posts JSON without an Authorization header", async () => {
    const fetchFn = vi.fn(async () =>
      jsonResponse(200, { access_token: "abc", token_type: "bearer" }),
    ) as unknown as typeof fetch;
    const client = makeClient(fetchFn, "should-not-be-sent");
    const result = await client.login({ email: "a@b.co", password: "secret-password" });
    expect(result.access_token).toBe("abc");
    const [url, init] = (fetchFn as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(url).toBe("https://api.example.test/auth/login");
    expect(init.method).toBe("POST");
    expect(init.headers).not.toHaveProperty("Authorization");
    expect(JSON.parse(init.body)).toEqual({ email: "a@b.co", password: "secret-password" });
  });

  it("search posts to /recommendations/search with the query body", async () => {
    const fetchFn = vi.fn(async () =>
      jsonResponse(200, { recommendations: [], mode: "semantic", message: null }),
    ) as unknown as typeof fetch;
    const client = makeClient(fetchFn);
    const result = await client.searchRecommendations({ query: "cozy fantasy", limit: 4 }, "tok");
    expect(result.mode).toBe("semantic");
    const [url, init] = (fetchFn as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(url).toBe("https://api.example.test/recommendations/search");
    expect(init.headers["Authorization"]).toBe("Bearer tok");
    expect(JSON.parse(init.body)).toEqual({ query: "cozy fantasy", limit: 4 });
  });

  it("library delete handles 204 No Content", async () => {
    const fetchFn = vi.fn(async () => jsonResponse(204, undefined)) as unknown as typeof fetch;
    const client = makeClient(fetchFn);
    await expect(client.removeFromLibrary(7, "tok")).resolves.toBeUndefined();
    const [url, init] = (fetchFn as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(url).toBe("https://api.example.test/library/7");
    expect(init.method).toBe("DELETE");
  });
});

describe("api client errors", () => {
  it("surfaces FastAPI string detail with status", async () => {
    const fetchFn = vi.fn(async () =>
      jsonResponse(401, { detail: "Invalid email or password" }),
    ) as unknown as typeof fetch;
    const client = makeClient(fetchFn);
    await expect(client.login({ email: "a@b.co", password: "x-password" })).rejects.toMatchObject({
      status: 401,
      message: "Invalid email or password",
    });
  });

  it("flattens 422 validation arrays into readable messages", async () => {
    const fetchFn = vi.fn(async () =>
      jsonResponse(422, {
        detail: [{ loc: ["body", "password"], msg: "String should have at least 8 characters" }],
      }),
    ) as unknown as typeof fetch;
    const client = makeClient(fetchFn);
    await expect(
      client.register({ username: "abc", email: "a@b.co", password: "short" }),
    ).rejects.toMatchObject({ status: 422, message: "password: String should have at least 8 characters" });
  });

  it("maps fetch failures to a network ApiError", async () => {
    const fetchFn = vi.fn(async () => {
      throw new TypeError("fetch failed");
    }) as unknown as typeof fetch;
    const client = makeClient(fetchFn);
    await expect(client.listBooks()).rejects.toBeInstanceOf(ApiError);
    await expect(client.listBooks()).rejects.toMatchObject({ kind: "network" });
  });

  it("aborts after the configured timeout and reports kind=timeout", async () => {
    const fetchFn = vi.fn((_url: unknown, init: { signal: AbortSignal }) => {
      return new Promise((_resolve, reject) => {
        init.signal.addEventListener("abort", () => {
          const err = new Error("aborted");
          err.name = "AbortError";
          reject(err);
        });
      });
    }) as unknown as typeof fetch;
    const client = makeClient(fetchFn);
    await expect(
      client.request("/books/", { timeoutMs: 10, token: null }),
    ).rejects.toMatchObject({ kind: "timeout" });
  });

  it("fails fast with kind=not-configured when no base URL is set", async () => {
    const fetchFn = vi.fn(async () => jsonResponse(200, [])) as unknown as typeof fetch;
    const client = createApiClient({ baseUrl: "", fetchFn, getToken: () => null });
    await expect(client.listBooks()).rejects.toMatchObject({ kind: "not-configured" });
    expect(fetchFn).not.toHaveBeenCalled();
  });
});
