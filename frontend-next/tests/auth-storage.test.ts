import { describe, expect, it } from "vitest";
import { clearStoredToken, readStoredToken, writeStoredToken, TOKEN_KEY } from "../src/lib/auth";
import { safeNextPath } from "../src/components/google-button";
import type { StorageLike } from "../src/lib/auth";

function fakeStorage(): StorageLike & { data: Map<string, string> } {
  const data = new Map<string, string>();
  return {
    data,
    getItem: (k) => data.get(k) ?? null,
    setItem: (k, v) => void data.set(k, v),
    removeItem: (k) => void data.delete(k),
  };
}

describe("token storage helpers", () => {
  it("round-trips the bearer token under the app key", () => {
    const storage = fakeStorage();
    expect(readStoredToken(storage)).toBeNull();
    writeStoredToken("jwt-abc", storage);
    expect(storage.data.get(TOKEN_KEY)).toBe("jwt-abc");
    expect(readStoredToken(storage)).toBe("jwt-abc");
    clearStoredToken(storage);
    expect(readStoredToken(storage)).toBeNull();
  });

  it("tolerates null storage (SSR / unavailable storage)", () => {
    expect(readStoredToken(null)).toBeNull();
    expect(() => writeStoredToken("x", null)).not.toThrow();
    expect(() => clearStoredToken(null)).not.toThrow();
  });
});

describe("safeNextPath", () => {
  it("honours same-origin relative paths only", () => {
    expect(safeNextPath("/library")).toBe("/library");
    expect(safeNextPath("/discover?genre=Fantasy")).toBe("/discover?genre=Fantasy");
    expect(safeNextPath("//evil.example.com")).toBe("/");
    expect(safeNextPath("https://evil.example.com")).toBe("/");
    expect(safeNextPath(null)).toBe("/");
    expect(safeNextPath("")).toBe("/");
  });
});
