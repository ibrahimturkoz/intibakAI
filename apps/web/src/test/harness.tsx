import { cleanup, render, waitFor } from "@testing-library/react";
import axe from "axe-core";
import type { ReactElement } from "react";
import { afterEach, beforeEach, expect, vi } from "vitest";
import { routes } from "@/test/fixtures";

export type Call = { method: string; path: string; body: unknown };
export type Handler = unknown | ((call: Call) => unknown);

export class Reply {
  constructor(
    public status: number,
    public body: unknown = { detail: "error" },
  ) {}
}

export const router = { push: vi.fn(), refresh: vi.fn() };

export function mockApi(overrides: Record<string, Handler> = {}) {
  const table: Record<string, Handler> = { ...routes, ...overrides };
  const calls: Call[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = String(input);
    const path = url.startsWith("/api") ? url.slice(4) : new URL(url).pathname;
    const method = (init.method ?? "GET").toUpperCase();
    const body = typeof init.body === "string" ? JSON.parse(init.body) : init.body;
    const call = { method, path, body };
    calls.push(call);
    const key = `${method} ${path}`;
    const handler = key in table ? table[key] : new Reply(404);
    const value = typeof handler === "function" ? await handler(call) : handler;
    if (value instanceof Reply) {
      if (value.status === 204) return new Response(null, { status: 204 });
      return Response.json(value.body, {
        status: value.status,
        headers: { "x-correlation-id": "ref-1" },
      });
    }
    return Response.json(value);
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls, table };
}

export function setupHarness() {
  beforeEach(() => {
    router.push.mockReset();
    router.refresh.mockReset();
    window.localStorage.clear();
    document.documentElement.classList.remove("dark");
    vi.stubGlobal(
      "matchMedia",
      vi.fn(() => ({ matches: false, addEventListener() {}, removeEventListener() {} })),
    );
  });
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });
}

export async function renderSettled(element: ReactElement) {
  const view = render(element);
  await waitFor(() => {
    expect(view.container.querySelector('[aria-busy="true"]')).toBeNull();
  });
  return view;
}

export async function axeViolations(container: Element) {
  const results = await axe.run(container, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    // jsdom cannot paint; contrast is checked in the browser suite (e2e/).
    rules: { "color-contrast": { enabled: false } },
  });
  return results.violations.map((item) => `${item.id}: ${item.nodes[0]?.html ?? ""}`);
}

/** Stable outline of what a screen shows: tags, layout classes and visible text. */
export function outline(node: Node, depth = 0): string[] {
  if (node.nodeType === Node.TEXT_NODE) {
    const text = (node.textContent ?? "").replace(/\s+/g, " ").trim();
    return text ? [`${"  ".repeat(depth)}"${text}"`] : [];
  }
  if (!(node instanceof Element)) return [];
  const tag = node.tagName.toLowerCase();
  if (tag === "svg") return [`${"  ".repeat(depth)}svg`];
  const attrs = ["role", "type", "href", "aria-label", "aria-busy", "aria-live", "disabled"]
    .filter((name) => node.hasAttribute(name))
    .map((name) => `${name}=${node.getAttribute(name)}`);
  const classes = (node.getAttribute("class") ?? "").split(/\s+/).filter(Boolean).sort();
  const head = [tag, ...attrs, classes.length ? `.${classes.join(".")}` : ""]
    .filter(Boolean)
    .join(" ");
  return [
    `${"  ".repeat(depth)}${head}`,
    ...Array.from(node.childNodes).flatMap((child) => outline(child, depth + 1)),
  ];
}
