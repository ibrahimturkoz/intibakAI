"""End-to-end: synthetic application -> suggestion -> commission decision -> report."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

import pymupdf
import pytest
from fastapi import FastAPI
from intibak_api.agents.evaluate import load_eval_set
from intibak_api.applications.jobs import process_recommendation
from intibak_api.models.entities import Application, AuditLog, Decision, Report
from sqlalchemy import func, select

from auth_helpers import bearer_for, client_for, create_user, make_local_app

CASES = [
    (case["case_id"], case["payload"]["application_type"]) for case in load_eval_set()["cases"]
]


def _decision_count(app: FastAPI) -> int:
    with app.state.session_factory() as db:
        return int(db.scalar(select(func.count()).select_from(Decision)) or 0)


@pytest.mark.parametrize(
    ("application_type", "outcome"),
    [("muafiyet", "onay"), ("dgs", "red"), ("yatay_gecis", "degisiklik")],
)
def test_application_to_report(tmp_path: Path, application_type: str, outcome: str) -> None:
    app = make_local_app(tmp_path, storage_path=str(tmp_path / "objects"))
    student = bearer_for(
        app, create_user(app, "s@ogr.bartin.edu.tr", "student"), mfa_verified=False
    )
    member = bearer_for(app, create_user(app, "m@bartin.edu.tr", "commission_member"))
    chair = bearer_for(app, create_user(app, "c@bartin.edu.tr", "commission_chair"))
    client = client_for(app)

    created = client.post(
        "/applications", json={"application_type": application_type}, headers=student
    )
    assert created.status_code == 201
    app_id = created.json()["id"]
    assert created.json()["status"] == "draft"

    submitted = client.post(f"/applications/{app_id}/submit", json={}, headers=student)
    assert submitted.status_code == 202
    detail = client.get(f"/applications/{app_id}", headers=student).json()
    assert detail["status"] == "awaiting_commission"
    suggestion = detail["recommendation"]
    assert suggestion["kind"] == "oneri"
    assert suggestion["application_type"] == application_type
    assert suggestion["final_decision"] is None
    assert detail["decisions"] == []
    assert _decision_count(app) == 0

    base = f"/commission/applications/{app_id}"
    assert client.post(f"{base}/finalize", headers=chair).json()["detail"] == "decision_required"
    assert client.post(f"{base}/reports", headers=chair).status_code == 409

    for item in suggestion["items"]:
        recorded = client.post(
            f"{base}/decisions",
            json={
                "target_code": item["target_code"],
                "source_codes": item["source_codes"],
                "outcome": outcome,
                "rationale": "Komisyon satiri sentetik senaryoda inceledi.",
            },
            headers=member,
        )
        assert recorded.status_code == 200
        assert recorded.json()["ai_suggested"] is False

    assert client.post(f"{base}/finalize", headers=member).status_code == 403
    finalized = client.post(f"{base}/finalize", headers=chair)
    assert finalized.status_code == 200
    assert finalized.json()["status"] == "decided"

    # A late duplicate worker job must leave the commission outcome untouched.
    process_recommendation(app.state.settings, app.state.session_factory, UUID(app_id))
    assert client.get(f"/applications/{app_id}", headers=student).json()["status"] == "decided"

    report = client.post(f"{base}/reports", headers=chair)
    assert report.status_code == 200
    report_id = report.json()["id"]
    with app.state.session_factory() as db:
        row = db.get(Report, UUID(report_id))
        assert row is not None and row.snapshot_payload is not None
        snapshot = row.snapshot_payload
        assert snapshot["application_type"] == application_type
        assert snapshot["rule_version"] == suggestion["rule_version"]
        for line, item in zip(snapshot["rows"], suggestion["items"], strict=True):
            assert line["ai_suggestion"] == item["disposition"]
            assert line["commission_decision"] == outcome

    pdf = client.get(f"/reports/{report_id}/pdf", headers=student)
    assert pdf.status_code == 200
    with pymupdf.open(stream=pdf.content, filetype="pdf") as document:
        text = " ".join(" ".join(page.get_text().split()) for page in document)
    compact = text.replace(" ", "")
    assert suggestion["items"][0]["target_code"] in compact
    assert client.get(f"/public/reports/{report_id}").json()["status"] == "gecerli"

    with app.state.session_factory() as db:
        actions = [entry for entry in db.scalars(select(AuditLog.action)).all()]
    for action in (
        "application.created",
        "application.queued",
        "application.submitted",
        "commission.decision_recorded",
        "commission.finalized",
        "report.requested",
    ):
        assert action in actions


def test_ai_output_never_creates_a_decision_record(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = bearer_for(
        app, create_user(app, "s@ogr.bartin.edu.tr", "student"), mfa_verified=False
    )
    chair = bearer_for(app, create_user(app, "c@bartin.edu.tr", "commission_chair"))
    client = client_for(app)
    for case_id, application_type in CASES:
        app_id = client.post(
            "/applications", json={"application_type": application_type}, headers=student
        ).json()["id"]
        attached = client.post(
            f"/applications/{app_id}/synthetic-case", json={"case_id": case_id}, headers=student
        )
        assert attached.status_code == 200
        assert client.post(f"/applications/{app_id}/submit", json={}, headers=student).is_success
        detail = client.get(f"/commission/applications/{app_id}", headers=chair).json()
        assert detail["recommendation"]["final_decision"] is None
        assert detail["recommendation"]["kind"] == "oneri"
        assert detail["decisions"] == []
        assert detail["decided_at"] is None
        assert detail["status"] == "awaiting_commission"
    assert _decision_count(app) == 0


def test_ai_flagged_decision_cannot_finalize(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    chair_id = create_user(app, "c@bartin.edu.tr", "commission_chair")
    chair = bearer_for(app, chair_id)
    client = client_for(app)
    app_id = client.post("/applications", json={}, headers=student).json()["id"]
    draft_exception = client.post(
        f"/commission/applications/{app_id}/exceptions",
        json={"kind": "ects_cap", "rationale": "Taslak uzerinde istisna denenemez."},
        headers=chair,
    )
    assert draft_exception.status_code == 409
    client.post(f"/applications/{app_id}/submit", json={}, headers=student)
    with app.state.session_factory() as db:
        db.add(
            Decision(
                application_id=UUID(app_id),
                reviewer_user_id=chair_id,
                source_course_code="MAT101",
                source_course_name="Matematik I",
                target_course_code="BARU-MAT101",
                target_course_name="Matematik 1",
                outcome="onay",
                rationale="AI kaynakli sahte kayit",
                ai_suggested=True,
            )
        )
        db.commit()
    blocked = client.post(f"/commission/applications/{app_id}/finalize", headers=chair)
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "ai_output_cannot_finalize"
    with app.state.session_factory() as db:
        stored = db.get(Application, UUID(app_id))
        assert stored is not None and stored.status == "awaiting_commission"
