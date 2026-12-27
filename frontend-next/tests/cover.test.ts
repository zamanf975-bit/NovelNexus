import { describe, expect, it } from "vitest";
import { joinList, normalizeCoverUrl, splitListInput } from "../src/lib/cover";

describe("normalizeCoverUrl", () => {
  it("upgrades http to https", () => {
    expect(normalizeCoverUrl("http://covers.example.com/a.jpg")).toBe(
      "https://covers.example.com/a.jpg",
    );
  });

  it("keeps https URLs", () => {
    expect(normalizeCoverUrl("https://covers.example.com/a.jpg?x=1")).toBe(
      "https://covers.example.com/a.jpg?x=1",
    );
  });

  it("rejects empty, relative, credentialed, and non-http URLs", () => {
    expect(normalizeCoverUrl(null)).toBeNull();
    expect(normalizeCoverUrl("   ")).toBeNull();
    expect(normalizeCoverUrl("/local/cover.jpg")).toBeNull();
    expect(normalizeCoverUrl("https://user:pass@covers.example.com/a.jpg")).toBeNull();
    expect(normalizeCoverUrl("javascript:alert(1)")).toBeNull();
    expect(normalizeCoverUrl("not a url")).toBeNull();
  });
});

describe("list input helpers", () => {
  it("splits comma input trimming empties", () => {
    expect(splitListInput(" Fantasy, , LitRPG ,")).toEqual(["Fantasy", "LitRPG"]);
    expect(splitListInput("")).toEqual([]);
  });

  it("joins lists for prefilled inputs", () => {
    expect(joinList(["Fantasy", "LitRPG"])).toBe("Fantasy, LitRPG");
    expect(joinList(null)).toBe("");
    expect(joinList(undefined)).toBe("");
  });
});
