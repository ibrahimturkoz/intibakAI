"""End-to-end check of a running synthetic demo through the web proxy."""

from __future__ import annotations

import argparse
import io
import time
import zipfile
from typing import Any

import httpx
import pymupdf

from intibak_api.auth.deps import ACCESS_COOKIE
from intibak_api.reports.language import ADVISORY_NOTICE


class SmokeError(RuntimeError):
    """Raised when the demo flow deviates from the expected path."""


def _check(condition: object, message: str) -> None:
    if not condition:
        raise SmokeError(message)


class _Session:
    def __init__(self, client: httpx.Client, prefix: str, role: str) -> None:
        self.client = client
        self.prefix = prefix
        login = client.post(f"{prefix}/auth/mock/login", json={"role": role})
        _check(login.status_code == 200, f"login failed for {role}")
        # The proxy forwards cookies only; send it explicitly over plain HTTP.
        self.headers = {"Cookie": f"{ACCESS_COOKIE}={login.json()['access_token']}"}

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> httpx.Response:
        response = self.client.request(
            method, f"{self.prefix}{path}", headers=self.headers, json=body
        )
        _check(response.is_success, f"{method} {path} returned {response.status_code}")
        return response


def _await_recommendation(student: _Session, app_id: str, timeout: float) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while True:
        detail: dict[str, Any] = student.call("GET", f"/applications/{app_id}").json()
        if detail["status"] == "awaiting_commission":
            return detail
        _check(time.monotonic() < deadline, "recommendation was not produced in time")
        time.sleep(0.2)


def run_smoke(client: httpx.Client, prefix: str = "/api", timeout: float = 30.0) -> str:
    config = client.get(f"{prefix}/auth/config").json()
    _check(config.get("demo_mode") is True, "target is not a demo environment")

    student = _Session(client, prefix, "student")
    created = student.call("POST", "/applications", {"application_type": "muafiyet"}).json()
    app_id = str(created["id"])
    student.call("POST", f"/applications/{app_id}/synthetic-case", {"case_id": "synth-muafiyet-ok"})
    student.call("POST", f"/applications/{app_id}/submit", {})
    detail = _await_recommendation(student, app_id, timeout)
    suggestion = detail["recommendation"]
    _check(suggestion["kind"] == "oneri", "AI output is not a suggestion")
    _check(suggestion["final_decision"] is None, "AI output carries a final decision")
    _check(detail["decisions"] == [], "a decision exists before commission review")

    chair = _Session(client, prefix, "commission_chair")
    base = f"/commission/applications/{app_id}"
    review = chair.call("GET", base).json()
    for item in review["recommendation"]["items"]:
        chair.call(
            "POST",
            f"{base}/decisions",
            {
                "target_code": item["target_code"],
                "source_codes": item["source_codes"],
                "outcome": "onay",
                "rationale": "Sentetik demo dogrulamasi: komisyon satiri inceledi.",
            },
        )
    _check(chair.call("POST", f"{base}/finalize").json()["status"] == "decided", "not decided")

    report_id = str(chair.call("POST", f"{base}/reports").json()["id"])
    pdf = student.call("GET", f"/reports/{report_id}/pdf").content
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        text = "".join("".join(page.get_text().split()) for page in document)
    notice = ADVISORY_NOTICE.replace(" ", "")
    _check("DEMO" in text and notice in text, "PDF lacks the demo or advisory notice")
    xlsx = chair.call("GET", f"/reports/{report_id}/xlsx").content
    with zipfile.ZipFile(io.BytesIO(xlsx)) as archive:
        sheet = archive.read("xl/worksheets/sheet1.xml").decode()
    _check("DEMO" in sheet and ADVISORY_NOTICE in sheet, "Excel lacks the demo or advisory notice")
    verified = client.get(f"{prefix}/public/reports/{report_id}").json()
    _check(verified["status"] == "gecerli", "report verification failed")
    return report_id


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Verify a running IntibakAI demo")
    parser.add_argument("--url", default="http://localhost:3000")
    args = parser.parse_args(argv)
    with httpx.Client(base_url=args.url, timeout=60.0) as client:
        page = client.get("/")
        _check(page.is_success and ADVISORY_NOTICE in page.text, "demo UI notice is missing")
        report_id = run_smoke(client)
    print(f"Demo akisi dogrulandi. Rapor: {report_id}")


if __name__ == "__main__":
    main()
