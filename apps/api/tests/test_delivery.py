"""Phase 12 gate A: demo flow, monitoring, backup and the delivery package."""

from __future__ import annotations

import base64
import io
import logging
import tarfile
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from fastapi import FastAPI
from intibak_api import demo, demo_smoke
from intibak_api.demo import backup_demo, demo_settings, restore_demo
from intibak_api.demo_monitor import log_demo_status
from intibak_api.demo_smoke import SmokeError, run_smoke
from intibak_api.main import create_app
from intibak_api.models.entities import Application
from intibak_api.quality.scenarios import REPO_ROOT
from intibak_api.reports.language import ADVISORY_NOTICE, assert_safe_report_text
from intibak_api.reports.metrics import METRIC_ROWS, measurement_appendix
from sqlalchemy import func, select

from auth_helpers import client_for

DELIVERY = REPO_ROOT / "docs" / "teslim"


@pytest.fixture
def app(tmp_path: Path) -> FastAPI:
    return create_app(demo_settings(tmp_path / "demo"))


def _count(app: FastAPI) -> int:
    with app.state.session_factory() as db:
        return int(db.scalar(select(func.count()).select_from(Application)) or 0)


def test_demo_flow_end_to_end(app: FastAPI) -> None:
    assert run_smoke(client_for(app), prefix="")


def test_smoke_refuses_non_demo_and_failures(app: FastAPI) -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json={"demo_mode": False}))
    with httpx.Client(transport=transport, base_url="http://demo") as client:
        with pytest.raises(SmokeError, match="not a demo"):
            run_smoke(client)
    student = demo_smoke._Session(client_for(app), "", "student")
    with pytest.raises(SmokeError, match="404"):
        student.call("GET", "/missing")
    draft = student.call("POST", "/applications", {}).json()["id"]
    with pytest.raises(SmokeError, match="not produced"):
        demo_smoke._await_recommendation(student, draft, timeout=0)


def test_smoke_cli(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(200, text=ADVISORY_NOTICE))
    real = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda **kwargs: real(transport=transport, base_url=kwargs["base_url"])
    )
    monkeypatch.setattr(demo_smoke, "run_smoke", lambda _: "r1")
    demo_smoke.main([])
    assert "r1" in capsys.readouterr().out


def test_demo_monitor_logs_errors_queue_and_cost(
    app: FastAPI, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Alembic's logging setup in other tests disables existing loggers.
    monkeypatch.setattr(logging.getLogger("intibak_api.demo"), "disabled", False)
    caplog.set_level(logging.INFO, logger="intibak_api.demo")
    assert log_demo_status(app) == {"queue_depth": 0, "demo_cost_usd": 0.0}
    caplog.clear()
    client = client_for(app)
    run_smoke(client, prefix="")
    assert [r.message for r in caplog.records].count("demo_status") == 3
    client.get("/applications")
    errors = [r for r in caplog.records if r.message == "demo_request_error"]
    assert errors and errors[0].__dict__["route"] == "/applications"


def test_backup_and_restore(app: FastAPI, tmp_path: Path) -> None:
    root = tmp_path / "demo"
    before = _count(app)
    payload = backup_demo(root)
    client = client_for(app)
    token = client.post("/auth/mock/login", json={"role": "student"}).json()["access_token"]
    client.post("/applications", json={}, headers={"Authorization": f"Bearer {token}"})
    assert _count(app) == before + 1
    app.state.session_factory.kw["bind"].dispose()
    restore_demo(payload, root)
    assert _count(app) == before


def test_backup_rejects_invalid_input(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        backup_demo(tmp_path)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz"):
        pass
    with pytest.raises(ValueError, match="demo.db"):
        restore_demo(base64.b64encode(buffer.getvalue()).decode(), tmp_path / "demo")


def test_backup_cli(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    restored: list[str] = []
    monkeypatch.setattr(demo, "backup_demo", lambda: "payload")
    monkeypatch.setattr(demo, "restore_demo", restored.append)
    monkeypatch.setattr("sys.stdin", io.StringIO("payload"))
    demo.main(["backup"])
    demo.main(["restore"])
    assert "payload" in capsys.readouterr().out
    assert restored == ["payload"]


def test_compose_demo_is_local_and_secret_free() -> None:
    text = (REPO_ROOT / "docker-compose.demo.yml").read_text(encoding="utf-8")
    compose: dict[str, Any] = yaml.safe_load(text)
    api, web = compose["services"]["api"], compose["services"]["web"]
    assert "${" not in text
    assert "ports" not in api and api["networks"] == ["backend"]
    assert compose["networks"]["backend"]["internal"] is True
    assert web["ports"] == ["127.0.0.1:3000:3000"]
    assert "intibak_api.demo" in api["command"]


def test_written_report_matches_stage_a() -> None:
    report = (DELIVERY / "teslim-raporu.md").read_text(encoding="utf-8")
    stage_a = (REPO_ROOT / "docs" / "kalite" / "olcum-raporu-asama-a.md").read_text(
        encoding="utf-8"
    )
    assert_safe_report_text(report)
    assert ADVISORY_NOTICE in report
    assert "%" not in report
    rows = [line for line in stage_a.splitlines() if line.startswith("| ") and "---" not in line]
    headers = {"| Aşama |", "| Kontrol |", "| Alan |", "| Metrik |"}
    for line in rows:
        if not any(line.startswith(header) for header in headers):
            assert line in report
    for row in METRIC_ROWS:
        assert f"| {row['name']} | {row['synthetic']} |" in stage_a
    assert "Aşama B" in measurement_appendix()["second_pass"]


def test_delivery_package_is_complete() -> None:
    for name in (
        "README.md",
        "teslim-raporu.md",
        "kaynak-kod-teslimi.md",
        "imha-listesi.md",
        "demo-ortami.md",
        "kullanim-notu.md",
    ):
        assert (DELIVERY / name).is_file()
    assert (REPO_ROOT / "CHANGELOG.md").is_file()
    assert not list(REPO_ROOT.glob("LICENSE*"))
