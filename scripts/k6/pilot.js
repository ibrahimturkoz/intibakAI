import http from "k6/http";
import { check, sleep } from "k6";
import { Rate, Trend } from "k6/metrics";

const BASE = __ENV.BASE_URL || "http://127.0.0.1:8000";
const APPS = Number(__ENV.APPLICATIONS || "20");
const MODE = __ENV.MODE || "batch";

const startFail = new Rate("job_start_errors");
const startTrend = new Trend("job_start_ms");
const batchTrend = new Trend("batch_complete_ms");

export const options = {
  scenarios:
    MODE === "endurance"
      ? {
          endurance: {
            executor: "constant-vus",
            vus: 10,
            duration: "30s",
          },
        }
      : {
          batch: {
            executor: "per-vu-iterations",
            vus: 1,
            iterations: 1,
            maxDuration: APPS <= 20 ? "3m" : "8m",
          },
        },
  thresholds: {
    job_start_errors: ["rate<0.01"],
    job_start_ms: ["p(95)<500"],
    http_req_failed: ["rate<0.01"],
  },
};

function login() {
  const res = http.post(`${BASE}/auth/mock/login`, JSON.stringify({ role: "student" }), {
    headers: { "Content-Type": "application/json" },
  });
  check(res, { "login 200": (r) => r.status === 200 });
  return res.json("access_token");
}

function authHeaders(token) {
  return {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  };
}

function submitOne(token) {
  const headers = authHeaders(token);
  const created = http.post(`${BASE}/applications`, JSON.stringify({ application_type: "muafiyet" }), {
    headers,
  });
  check(created, { "create 201": (r) => r.status === 201 });
  const applicationId = created.json("id");
  http.post(
    `${BASE}/applications/${applicationId}/synthetic-case`,
    JSON.stringify({ case_id: "synth-muafiyet-ok" }),
    { headers },
  );
  const started = Date.now();
  const submitted = http.post(`${BASE}/applications/${applicationId}/submit`, JSON.stringify({}), {
    headers,
  });
  startTrend.add(Date.now() - started);
  const ok = submitted.status === 202 && submitted.json("job_id");
  startFail.add(!ok);
  check(submitted, { "submit 202": (r) => r.status === 202 });
  const deadline = Date.now() + 180000;
  while (Date.now() < deadline) {
    const detail = http.get(`${BASE}/applications/${applicationId}`, { headers });
    if (detail.status === 200 && detail.json("status") === "awaiting_commission") {
      return true;
    }
    sleep(0.2);
  }
  startFail.add(true);
  return false;
}

export default function () {
  const token = login();
  if (MODE === "endurance") {
    submitOne(token);
    return;
  }
  const batchStarted = Date.now();
  for (let i = 0; i < APPS; i += 1) {
    submitOne(token);
  }
  batchTrend.add(Date.now() - batchStarted);
}
