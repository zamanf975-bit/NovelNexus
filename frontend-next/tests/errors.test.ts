import { describe, expect, it } from "vitest";
import { ApiError, friendlyError } from "../src/lib/errors";

describe("friendlyError", () => {
  it("maps not-configured to configuration guidance", () => {
    const msg = friendlyError(new ApiError("no url", { kind: "not-configured" }));
    expect(msg).toContain("NEXT_PUBLIC_API_URL");
  });

  it("maps timeout and network kinds to calm messages", () => {
    expect(friendlyError(new ApiError("t", { kind: "timeout" }))).toContain("longer than expected");
    expect(friendlyError(new ApiError("n", { kind: "network" }))).toContain("Cannot reach");
  });

  it("maps credential failures like the Streamlit app", () => {
    const msg = friendlyError(new ApiError("Invalid email or password", { status: 401 }));
    expect(msg).toBe("The email or password you entered is incorrect.");
  });

  it("maps duplicate-account errors", () => {
    const msg = friendlyError(new ApiError("Email already registered", { status: 409 }));
    expect(msg).toContain("already exists");
  });

  it("maps not-found errors", () => {
    expect(friendlyError(new ApiError("Book not found", { status: 404 }))).toContain("couldn't find");
  });

  it("passes through other API messages unchanged", () => {
    expect(friendlyError(new ApiError("Profile genre invalid", { status: 422 }))).toBe(
      "Profile genre invalid",
    );
  });

  it("handles plain Error and unknown values", () => {
    expect(friendlyError(new Error("boom"))).toBe("boom");
    expect(friendlyError(42)).toContain("Something went wrong");
  });
});
