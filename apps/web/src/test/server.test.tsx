// @vitest-environment node
import { NextRequest } from "next/server";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { GET as securityTxt } from "@/app/.well-known/security.txt/route";
import AdminPage from "@/app/admin/page";
import * as proxy from "@/app/api/[...path]/route";
import CommissionReviewPage from "@/app/commission/applications/[id]/page";
import CommissionPage from "@/app/commission/page";
import ConsentPage from "@/app/consent/page";
import VerifyPage from "@/app/dogrula/[id]/page";
import KvkkPage from "@/app/kvkk/page";
import RootLayout from "@/app/layout";
import LoginPage from "@/app/login/page";
import NotificationsPage from "@/app/notifications/page";
import Home from "@/app/page";
import StudentApplicationPage from "@/app/student/applications/[id]/page";
import StudentPage from "@/app/student/page";
import { api, ApiError, apiPath, errorMessage } from "@/lib/api";
import { dispositionLabel, statusLabel, typeLabel } from "@/lib/copy";
import { homeForRole } from "@/lib/roles";
import { apiGet, getSession, isDemoMode } from "@/lib/session";
import { middleware } from "@/middleware";
import { APP_ID } from "@/test/fixtures";

const jar = vi.hoisted(() => ({ token: undefined as string | undefined }));

vi.mock("next/headers", () => ({
  cookies: async () => ({
    get: () => (jar.token ? { value: jar.token } : undefined),
  }),
  headers: async () => new Headers({ "x-nonce": "n0nce" }),
}));
vi.mock("@/app/globals.css", () => ({}));
vi.mock("next/font/google", () => ({
  IBM_Plex_Sans: () => ({ variable: "sans" }),
  IBM_Plex_Mono: () => ({ variable: "mono" }),
}));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push() {}, refresh() {} }) }));

const params = { params: Promise.resolve({ id: APP_ID }) };

beforeEach(() => {
  jar.token = undefined;
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe("session", () => {
  it("reads the session from the HttpOnly cookie", async () => {
    expect(await getSession()).toBeNull();
    expect(await apiGet("/x")).toBeNull();
    jar.token = "t";
    const fetchMock = vi.fn(async () => Response.json({ role: "student" }));
    vi.stubGlobal("fetch", fetchMock);
    expect(await getSession()).toEqual({ role: "student" });
    expect(await apiGet("/x")).toEqual({ role: "student" });
    vi.stubGlobal("fetch", async () => new Response(null, { status: 401 }));
    expect(await getSession()).toBeNull();
    expect(await apiGet("/x")).toBeNull();
    vi.stubGlobal("fetch", async () => {
      throw new Error("down");
    });
    expect(await getSession()).toBeNull();
  });

  it("reads demo mode from the API", async () => {
    vi.stubGlobal("fetch", async () => Response.json({ demo_mode: true }));
    expect(await isDemoMode()).toBe(true);
    expect(renderToStaticMarkup(await RootLayout({ children: <p>x</p> }))).toContain(
      "Demo – sentetik veri.",
    );
    vi.stubGlobal("fetch", async () => new Response(null, { status: 500 }));
    expect(await isDemoMode()).toBe(false);
    vi.stubGlobal("fetch", async () => {
      throw new Error("down");
    });
    expect(await isDemoMode()).toBe(false);
  });

  it("maps roles to their home pages", () => {
    expect(homeForRole("student")).toBe("/student");
    expect(homeForRole("commission_member")).toBe("/commission");
    expect(homeForRole("faculty_admin")).toBe("/admin");
    expect(homeForRole("other")).toBe("/login");
  });
});

describe("pages", () => {
  it("renders the home page for guests and users", async () => {
    expect(renderToStaticMarkup(await Home())).toContain("Giriş yap");
    jar.token = "t";
    vi.stubGlobal("fetch", async () => Response.json({ role: "commission_chair" }));
    expect(renderToStaticMarkup(await Home())).toContain('href="/commission"');
    expect((await CommissionReviewPage(params)).props.canFinalize).toBe(true);
  });

  it("wires each route to its screen", async () => {
    for (const Page of [
      AdminPage,
      CommissionPage,
      ConsentPage,
      KvkkPage,
      LoginPage,
      NotificationsPage,
      StudentPage,
    ]) {
      expect(renderToStaticMarkup(<Page />)).not.toBe("");
    }
    expect((await StudentApplicationPage(params)).props.applicationId).toBe(APP_ID);
    expect((await VerifyPage(params)).props.reportId).toBe(APP_ID);
  });

  it("renders the root layout in Turkish with a nonce", async () => {
    const html = renderToStaticMarkup(await RootLayout({ children: <p>içerik</p> }));
    expect(html).toContain('lang="tr"');
    expect(html).toContain('nonce="n0nce"');
  });
});

describe("edge", () => {
  it("sets security headers", async () => {
    const http = middleware(new NextRequest("http://localhost/help"));
    expect(http.headers.get("content-security-policy")).toContain("frame-ancestors 'none'");
    expect(http.headers.get("strict-transport-security")).toBeNull();
    const https = middleware(new NextRequest("https://localhost/help"));
    expect(https.headers.get("strict-transport-security")).toContain("preload");
    expect(await securityTxt().text()).toContain("Contact:");
  });

  it("proxies API calls without leaking unrelated headers", async () => {
    const fetchMock = vi.fn<(url: string, init: RequestInit) => Promise<Response>>(async () => {
      const headers = new Headers({ "content-type": "application/json", "x-internal": "1" });
      headers.append("set-cookie", "intibak_access=a; HttpOnly");
      return new Response("{}", { status: 201, headers });
    });
    vi.stubGlobal("fetch", fetchMock);
    const context = { params: Promise.resolve({ path: ["applications", "1"] }) };
    for (const method of ["GET", "POST", "PUT", "PATCH", "DELETE"] as const) {
      const request = new NextRequest("http://localhost/api/applications/1?x=1", {
        method,
        headers: {
          cookie: "intibak_access=a",
          "content-type": "application/json",
          "x-correlation-id": "c1",
          authorization: "Bearer leak",
        },
        body: method === "GET" ? undefined : "{}",
      });
      const response = await proxy[method](request, context);
      expect(response.status).toBe(201);
      expect(response.headers.get("set-cookie")).toContain("HttpOnly");
      expect(response.headers.get("x-internal")).toBeNull();
    }
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toMatch(/\/applications\/1\?x=1$/);
    expect(new Headers(init.headers).get("authorization")).toBeNull();
  });
});

describe("client helpers", () => {
  it("handles empty and failed responses", async () => {
    expect(apiPath("health")).toBe("/api/health");
    vi.stubGlobal("fetch", async () => new Response(null, { status: 204 }));
    expect(await api("/x", { method: "POST", body: new Blob(["a"]) })).toBeUndefined();
    vi.stubGlobal("fetch", async () => new Response(null, { status: 500 }));
    await expect(api("/x")).rejects.toBeInstanceOf(ApiError);
    expect(errorMessage(new TypeError("network")).reference).toBe("yok");
  });

  it("falls back to raw labels", () => {
    expect(statusLabel("zzz")).toBe("zzz");
    expect(typeLabel("zzz")).toBe("zzz");
    expect(dispositionLabel("zzz")).toBe("zzz");
  });
});
