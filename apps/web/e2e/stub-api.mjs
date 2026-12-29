// Synthetic API for browser tests. Serves the same fixtures as the unit suite.
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { stripTypeScriptTypes } from "node:module";

const source = readFileSync(new URL("../src/test/fixtures.ts", import.meta.url), "utf8");
const js = stripTypeScriptTypes(source);
const { routes } = await import(`data:text/javascript,${encodeURIComponent(js)}`);

createServer((request, response) => {
  const path = new URL(request.url ?? "/", "http://stub").pathname;
  if (path === "/health") {
    response.end("ok");
    return;
  }
  const key = `${request.method} ${path}`;
  let body = routes[key];
  if (key === "GET /auth/me") {
    const role = /intibak_access=([\w]+)/.exec(request.headers.cookie ?? "")?.[1];
    body = role ? { subject: `mock:${role}`, role, display_name: "Demo Kullanıcı" } : undefined;
  }
  response.statusCode = body === undefined ? 404 : 200;
  response.setHeader("content-type", "application/json");
  response.end(JSON.stringify(body ?? { detail: "not_found" }));
}).listen(Number(process.env.STUB_API_PORT ?? 4311), "127.0.0.1");
