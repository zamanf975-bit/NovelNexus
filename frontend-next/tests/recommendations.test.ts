import type { SupabaseClient } from "@supabase/supabase-js";
import { describe, expect, it } from "vitest";
import { SupabaseDemoError, fetchExcludedBookIds } from "../src/lib/recommendations";

function fakeClient(options: {
  user: { id: string } | null;
  mapping?: Array<{ legacy_user_id: number }>;
  entries?: Array<{ book_id: number }>;
  mappingError?: { message: string } | null;
  entriesError?: { message: string } | null;
}) {
  const calls: string[] = [];
  const client = {
    auth: {
      getUser: async () => ({ data: { user: options.user }, error: null }),
    },
    from(table: string) {
      calls.push(table);
      return {
        select: () => ({
          eq: async () => {
            if (table === "user_auth_mapping") {
              return options.mappingError
                ? { data: null, error: options.mappingError }
                : { data: options.mapping ?? [], error: null };
            }
            return options.entriesError
              ? { data: null, error: options.entriesError }
              : { data: options.entries ?? [], error: null };
          },
        }),
      };
    },
  };

  return { client: client as unknown as SupabaseClient, calls };
}

describe("fetchExcludedBookIds", () => {
  it("returns no exclusions for guests without querying the mapping", async () => {
    const { client, calls } = fakeClient({ user: null });
    const result = await fetchExcludedBookIds(client);
    expect(result.size).toBe(0);
    expect(calls).toEqual([]);
  });

  it("throws a clear library error when the account has no mapping row", async () => {
    const { client } = fakeClient({ user: { id: "user-1" }, mapping: [] });
    const promise = fetchExcludedBookIds(client);
    await expect(promise).rejects.toBeInstanceOf(SupabaseDemoError);
    await expect(promise).rejects.toThrow(/not mapped to a NovelNexus library yet/);
  });

  it("loads library exclusions for a mapped account using the legacy user id", async () => {
    const { client, calls } = fakeClient({
      user: { id: "user-1" },
      mapping: [{ legacy_user_id: 7 }],
      entries: [{ book_id: 3 }, { book_id: 9 }],
    });
    const result = await fetchExcludedBookIds(client);
    expect([...result].sort((a, b) => a - b)).toEqual([3, 9]);
    expect(calls).toEqual(["user_auth_mapping", "user_library_entries"]);
  });

  it("surfaces mapping query failures as a library error", async () => {
    const { client } = fakeClient({
      user: { id: "user-1" },
      mappingError: { message: "database unavailable" },
    });
    await expect(fetchExcludedBookIds(client)).rejects.toMatchObject({
      name: "SupabaseDemoError",
      code: "library",
    });
  });
});