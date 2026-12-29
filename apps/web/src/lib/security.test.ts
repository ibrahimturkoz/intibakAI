import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

function walk(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = path.join(dir, name);
    return statSync(full).isDirectory() ? walk(full) : [full];
  });
}

describe("frontend security", () => {
  it("does not use dangerouslySetInnerHTML", () => {
    const files = walk(path.join(__dirname, "..")).filter((file) => file.endsWith(".tsx"));
    for (const file of files) {
      expect(readFileSync(file, "utf8")).not.toContain("dangerouslySetInnerHTML");
    }
  });

  it("sets HSTS preload and a restrictive Permissions-Policy", () => {
    const middleware = readFileSync(path.join(__dirname, "../middleware.ts"), "utf8");
    expect(middleware).toContain("includeSubDomains; preload");
    expect(middleware).toContain("Permissions-Policy");
    expect(middleware).toContain("camera=()");
  });

  it("publishes security.txt with a contact and expiry", () => {
    const route = readFileSync(
      path.join(__dirname, "../app/.well-known/security.txt/route.ts"),
      "utf8",
    );
    expect(route).toContain("Contact:");
    expect(route).toContain("Expires:");
  });
});
