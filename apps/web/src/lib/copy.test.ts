import { describe, expect, it } from "vitest";
import { AI_DISCLAIMER, dispositionLabel, typeLabel } from "./copy";

describe("copy", () => {
  it("keeps the human-in-the-loop disclaimer", () => {
    expect(AI_DISCLAIMER).toBe("AI önerisi, nihai karar komisyonundur");
  });

  it("does not expose graduate types", () => {
    expect(typeLabel("muafiyet")).toBe("Ders muafiyeti");
    expect(typeLabel("lisansustu")).toBe("lisansustu");
  });

  it("labels uncertain rows as left to the commission", () => {
    expect(dispositionLabel("komisyona_birak")).toBe("Komisyona bırak");
  });
});
