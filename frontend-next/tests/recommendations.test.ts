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

  it("returns no exclusions when the account has no mapping row", async () => {
    const { client } = fakeClient({ user: { id: "user-1" }, mapping: [] });
    const result = await fetchExcludedBookIds(client);
    expect(result.size).toBe(0);
  });

  it("returns no exclusions when the mapping query fails", async () => {
    const { client } = fakeClient({
      user: { id: "user-1" },
      mappingError: { message: "database unavailable" },
    });
    const result = await fetchExcludedBookIds(client);
    expect(result.size).toBe(0);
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
});