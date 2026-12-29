"""Demo mode stays synthetic and labels its outputs."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Any

import pymupdf
import pytest
import uvicorn
from fastapi import FastAPI
from fastapi.testclient import TestClient
from intibak_api import demo
from intibak_api.demo import DEMO_CASES, demo_settings, reset_demo, seed_demo
from intibak_api.main import create_app
from intibak_api.models.entities import Application, Decision
from intibak_api.runtime import RuntimeGateError, assert_runtime_gates
from sqlalchemy import func, select

from auth_helpers import client_for


def _login(client: TestClient, role: str) -> dict[str, str]:
    token = client.post("/auth/mock/login", json={"role": role}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def app(tmp_path: Path) -> FastAPI:
    return create_app(demo_settings(tmp_path))


@pytest.mark.parametrize(
    "override",
    [
        {"app_env": "production"},
        {"real_pilot_data": True},
        {"auth_mode": "local"},
        {"llm_provider": "local"},
        {"job_backend": "arq"},
        {"database_url": "sqlite:///./data/intibak.db"},
        {"otel_enabled": True},
        {"sentry_dsn": "https://example.invalid/1"},
        {"llm_external_enabled": True},
        {"rate_limit_backend": "redis"},
    ],
)
def test_demo_mode_refuses_non_demo_settings(tmp_path: Path, override: dict[str, Any]) -> None:
    with pytest.raises(RuntimeGateError, match="DEMO_MODE"):
        assert_runtime_gates(demo_settings(tmp_path).model_copy(update=override))


def test_seed_covers_all_types_without_decisions(app: FastAPI) -> None:
    client = client_for(app)
    assert client.get("/auth/config").json()["demo_mode"] is True
    rows = client.get("/applications", headers=_login(client, "student")).json()
    assert len(rows) == len(DEMO_CASES) + 1
    assert {row["application_type"] for row in rows} == {"muafiyet", "dgs", "yatay_gecis"}
    assert seed_demo(app.state.settings, app.state.session_factory) == 0
    with app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Decision)) == 0


def test_only_catalog_data_is_accepted(app: FastAPI) -> None:
    client = client_for(app)
    student = _login(client, "student")
    assert client.get("/synthetic/cases", headers=student).json()["uploads_enabled"] is False
    created = client.post("/applications", json={}, headers=student).json()
    url = f"/applications/{created['id']}"
    forged = {**created["draft_payload"], "notes": "gercek ogrenci verisi"}
    saved = client.patch(url, json={"draft_payload": forged}, headers=student).json()
    assert "notes" not in saved["draft_payload"]
    switched = client.patch(url, json={"application_type": "dgs"}, headers=student).json()
    assert switched["draft_payload"]["case_id"] == "synth-dgs-ok"

    upload = client.post(
        f"{url}/documents/upload-url",
        json={"content_type": "application/pdf", "size_bytes": 10},
        headers=student,
    )
    assert upload.status_code == 403
    for action in ("complete", "local-upload"):
        response = client.post(f"/documents/{created['id']}/{action}", headers=student)
        assert response.json()["detail"] == "demo_uploads_disabled"


def test_reports_carry_the_demo_mark(app: FastAPI) -> None:
    client = client_for(app)
    chair = _login(client, "commission_chair")
    app_id = client.get("/commission/applications", headers=chair).json()[0]["id"]
    base = f"/commission/applications/{app_id}"
    item = client.get(base, headers=chair).json()["recommendation"]["items"][0]
    client.post(
        f"{base}/decisions",
        json={
            "target_code": item["target_code"],
            "source_codes": item["source_codes"],
            "outcome": "onay",
            "rationale": "Demo komisyon incelemesi yapildi.",
        },
        headers=chair,
    )
    assert client.post(f"{base}/finalize", headers=chair).status_code == 200
    report_id = client.post(f"{base}/reports", headers=chair).json()["id"]
    pdf = pymupdf.open(stream=client.get(f"/reports/{report_id}/pdf", headers=chair).content)
    assert "DEMO" in pdf[0].get_text()
    xlsx = zipfile.ZipFile(
        io.BytesIO(client.get(f"/reports/{report_id}/xlsx", headers=chair).content)
    )
    assert "DEMO" in xlsx.read("xl/worksheets/sheet1.xml").decode()
    assert "DEMO" in xlsx.read("xl/workbook.xml").decode()


def test_reset_restores_the_seed(app: FastAPI, tmp_path: Path) -> None:
    client = client_for(app)
    client.post("/applications", json={}, headers=_login(client, "student"))
    assert reset_demo(tmp_path) == len(DEMO_CASES) + 1
    with app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Application)) == len(DEMO_CASES) + 1


def test_cli(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(demo, "reset_demo", lambda: 6)
    demo.main(["reset"])
    assert "6" in capsys.readouterr().out
    served: dict[str, Any] = {}
    monkeypatch.setattr("intibak_api.main.create_app", lambda settings: settings)
    monkeypatch.setattr(uvicorn, "run", lambda target, **kwargs: served.update(kwargs))
    demo.main(["serve", "--port", "8123"])
    assert served["host"] == "127.0.0.1" and served["port"] == 8123
    assert served["log_config"] is None and served["access_log"] is False
    demo.main(["serve", "--container"])
    assert served["host"] == "0.0.0.0"
