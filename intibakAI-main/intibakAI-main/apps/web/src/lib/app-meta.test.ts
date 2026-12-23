import { describe, expect, it } from "vitest";
import { homeTitle } from "./app-meta";

describe("homeTitle", () => {
  it("returns the Turkish product name", () => {
    expect(homeTitle()).toBe("İntibakAI");
  });
});
