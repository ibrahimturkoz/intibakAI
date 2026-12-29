// Starts the synthetic demo (API + web) on localhost, or resets its data.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const windows = process.platform === "win32";
const python = path.join(root, ".venv", windows ? "Scripts/python.exe" : "bin/python");
const next = path.join(root, "apps/web/node_modules/next/dist/bin/next");

if (!existsSync(python) || !existsSync(next)) {
  console.error("Bağımlılıklar eksik. Önce `uv sync --all-packages` ve `pnpm install` çalıştırın.");
  process.exit(1);
}

// Keep unrelated shell configuration out of the demo process.
const env = { ...process.env };
for (const key of Object.keys(env)) {
  if (
    /^(APP_ENV|DEMO_MODE|DATABASE_URL|AUTH_|LLM_|STORAGE_|REAL_PILOT|SENTRY_|JOB_BACKEND)/i.test(
      key,
    )
  ) {
    delete env[key];
  }
}
env.PYTHONUTF8 = "1";

const api = path.join(root, "apps/api");
if (process.argv[2] === "reset") {
  const result = spawnSync(python, ["-m", "intibak_api.demo", "reset"], {
    cwd: api,
    env,
    stdio: "inherit",
  });
  process.exit(result.status ?? 1);
}

const web = path.join(root, "apps/web");
const webEnv = {
  ...env,
  API_INTERNAL_URL: "http://127.0.0.1:8000",
  INTIBAK_DEMO_BUILD: "1",
  NEXT_TELEMETRY_DISABLED: "1",
};

function newest(target) {
  const stat = statSync(target);
  if (!stat.isDirectory()) return stat.mtimeMs;
  return Math.max(
    stat.mtimeMs,
    ...readdirSync(target).map((name) => newest(path.join(target, name))),
  );
}

const buildId = path.join(web, ".next/BUILD_ID");
const sources = Math.max(
  ...["src", "public", "next.config.ts", "package.json"].map((name) =>
    newest(path.join(web, name)),
  ),
);
if (!existsSync(buildId) || statSync(buildId).mtimeMs < sources) {
  console.log("Arayüz derleniyor, bu bir dakika sürebilir…");
  const build = spawnSync(process.execPath, [next, "build", "--turbopack"], {
    cwd: web,
    env: webEnv,
    stdio: "inherit",
  });
  if (build.status !== 0) process.exit(build.status ?? 1);
}

const children = [
  spawn(python, ["-m", "intibak_api.demo", "serve", "--port", "8000"], {
    cwd: api,
    env,
    stdio: "inherit",
  }),
  spawn(process.execPath, [next, "start", "-H", "localhost", "-p", "3000"], {
    cwd: web,
    env: webEnv,
    stdio: "inherit",
  }),
];

let stopping = false;
function stop(code) {
  if (stopping) return;
  stopping = true;
  for (const child of children) {
    if (child.exitCode !== null) continue;
    if (windows) spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"]);
    else child.kill("SIGTERM");
  }
  process.exit(code);
}
for (const child of children) child.on("exit", (code) => stop(code ?? 0));
process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));
console.log("Demo açılıyor: http://localhost:3000 (kapatmak için Ctrl+C)");
