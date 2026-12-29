from pathlib import Path
from uuid import UUID

import pymupdf
from intibak_api.models.entities import AuditLog, Report
from intibak_api.reports.metrics import METRIC_ROWS
from sqlalchemy import select

from auth_helpers import bearer_for, client_for, create_user, make_local_app

OCR_METRIC_NAMES = {row["name"] for row in METRIC_ROWS}


def _decided_application(tmp_path: Path) -> tuple[object, dict[str, str], dict[str, str], str]:
    app = make_local_app(tmp_path, storage_path=str(tmp_path / "objects"))
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    chair = create_user(app, "c@bartin.edu.tr", "commission_chair")
    member = create_user(app, "m@bartin.edu.tr", "commission_member")
    faculty = create_user(app, "f@bartin.edu.tr", "faculty_admin")
    client = client_for(app)
    student_headers = bearer_for(app, student, mfa_verified=False)
    chair_headers = bearer_for(app, chair)
    created = client.post(
        "/applications", json={"application_type": "muafiyet"}, headers=student_headers
    )
    application_id = created.json()["id"]
    submitted = client.post(
        f"/applications/{application_id}/submit", json={}, headers=student_headers
    )
    assert submitted.status_code == 202
    detail = client.get(f"/applications/{application_id}", headers=student_headers).json()
    target = detail["recommendation"]["items"][0]["target_code"]
    source = detail["recommendation"]["items"][0]["source_codes"]
    client.post(
        f"/commission/applications/{application_id}/exceptions",
        json={"kind": "ects_cap", "rationale": "YK yuzde 50 istisnasi gerekceli kayit."},
        headers=chair_headers,
    )
    client.post(
        f"/commission/applications/{application_id}/exceptions",
        json={
            "kind": "merge",
            "rationale": "Uc kaynak ders birlikte sayildi, gerekce yazildi.",
            "source_codes": ["MAT101", "MAT102", "MAT103"],
            "target_codes": [target],
        },
        headers=chair_headers,
    )
    decided = client.post(
        f"/commission/applications/{application_id}/decisions",
        json={
            "target_code": target,
            "source_codes": source,
            "outcome": "onay",
            "rationale": "Icerik uyumu komisyonca yeterli goruldu.",
        },
        headers=chair_headers,
    )
    assert decided.status_code == 200
    finalized = client.post(
        f"/commission/applications/{application_id}/finalize", headers=chair_headers
    )
    assert finalized.status_code == 200
    return (
        app,
        chair_headers,
        {
            "student": student_headers,
            "member": bearer_for(app, member),
            "faculty": bearer_for(app, faculty),
        },
        application_id,
    )


def test_synthetic_decision_report_keeps_ai_and_commission_apart(tmp_path: Path) -> None:
    app, chair_headers, others, application_id = _decided_application(tmp_path)
    client = client_for(app)
    created = client.post(
        f"/commission/applications/{application_id}/reports", headers=chair_headers
    )
    assert created.status_code == 200
    body = created.json()
    assert body["status"] == "ready"
    assert body["copy_scope"] == "system_copy"
    assert body["official_archive"] == "YOD-0006"
    report_id = body["id"]

    factory = app.state.session_factory
    with factory() as db:
        row = db.get(Report, UUID(report_id))
        assert row is not None
        snapshot = row.snapshot_payload
        assert snapshot is not None
        assert snapshot["institution"] == "Bartın Üniversitesi"
        assert snapshot["application_type"] == "muafiyet"
        assert snapshot["rule_version"]
        assert snapshot["pii"] is None
        assert snapshot["synthetic"] is True
        assert "ön inceleme yükünün azalmasına" in snapshot["workload_note"]
        line = snapshot["rows"][0]
        assert line["ai_suggestion_label"] != line["commission_decision_label"]
        assert line["commission_decision"] == "onay"
        assert line["raw_grade"]
        assert line["grade_table_label"]
        assert line["converted_grade"]
        kinds = {item["kind"] for item in snapshot["exceptions"]}
        assert "ects_cap" in kinds
        assert "merge" in kinds
        assert all(item["commission_rationale"] for item in snapshot["exceptions"])
        metric_names = {item["name"] for item in snapshot["metrics"]["rows"]}
        assert metric_names == OCR_METRIC_NAMES
        assert any(item["synthetic"] == "ölçülecek" for item in snapshot["metrics"]["rows"])
        html_blob = str(snapshot)
        assert "iş yükü sıfır" not in html_blob.casefold()

    pdf = client.get(f"/reports/{report_id}/pdf", headers=chair_headers)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    pdf_text = "\n".join(
        page.get_text() for page in pymupdf.open(stream=pdf.content, filetype="pdf")
    )
    flat = " ".join(pdf_text.split())
    assert "AI önerisi" in flat
    assert "Komisyon" in flat and "kararı" in flat
    assert line["raw_grade"] in flat
    assert line["grade_table_label"] in flat
    assert line["converted_grade"] in flat
    xlsx = client.get(f"/reports/{report_id}/xlsx", headers=chair_headers)
    assert xlsx.status_code == 200
    assert xlsx.content[:2] == b"PK"

    public = client.get(f"/public/reports/{report_id}")
    assert public.status_code == 200
    payload = public.json()
    assert set(payload) == {"report_id", "content_sha256", "status"}
    assert payload["status"] == "gecerli"
    assert "student" not in str(payload).casefold()

    tampered = client.post(
        f"/public/reports/{report_id}/verify",
        content=pdf.content[:-1] + b"X",
        headers={"content-type": "application/pdf"},
    )
    assert tampered.status_code == 200
    assert tampered.json()["matches"] is False
    assert tampered.json()["status"] == "gecersiz"

    intact = client.post(
        f"/public/reports/{report_id}/verify",
        content=pdf.content,
        headers={"content-type": "application/pdf"},
    )
    assert intact.json()["matches"] is True
    assert intact.json()["status"] == "gecerli"

    student_pdf = client.get(f"/reports/{report_id}/pdf", headers=others["student"])
    assert student_pdf.status_code == 200
    faculty_pdf = client.get(f"/reports/{report_id}/pdf", headers=others["faculty"])
    assert faculty_pdf.status_code == 200

    with factory() as db:
        actions = {row.action for row in db.scalars(select(AuditLog)).all()}
        assert "report.requested" in actions
        assert "report.downloaded" in actions
        stored = db.get(Report, UUID(report_id))
        assert stored is not None
        assert stored.storage_key is not None
        assert stored.storage_key.startswith("system-copies/")
        assert stored.retention_expires_at is None


def test_decision_change_invalidates_previous_report(tmp_path: Path) -> None:
    app, chair_headers, _others, application_id = _decided_application(tmp_path)
    client = client_for(app)
    created = client.post(
        f"/commission/applications/{application_id}/reports", headers=chair_headers
    )
    report_id = created.json()["id"]
    undone = client.post(f"/commission/applications/{application_id}/undo", headers=chair_headers)
    assert undone.status_code == 200
    public = client.get(f"/public/reports/{report_id}")
    assert public.json()["status"] == "iptal"
    stale = client.get(f"/reports/{report_id}/pdf", headers=chair_headers)
    assert stale.status_code == 409


def test_worker_job_renders_pdf_and_excel(tmp_path: Path) -> None:
    from intibak_api.reports.jobs import process_report

    app, chair_headers, _others, application_id = _decided_application(tmp_path)
    client = client_for(app)
    created = client.post(
        f"/commission/applications/{application_id}/reports", headers=chair_headers
    )
    report_id = UUID(created.json()["id"])
    factory = app.state.session_factory
    with factory() as db:
        row = db.get(Report, report_id)
        assert row is not None
        row.status = "pending"
        row.storage_key = None
        db.commit()
    status = process_report(app.state.settings, factory, app.state.storage, report_id)
    assert status == "ready"


def test_pdf_has_language_and_pdfa_markers(tmp_path: Path) -> None:
    from intibak_api.reports.pdf import pdf_catalog_flags

    app, chair_headers, _others, application_id = _decided_application(tmp_path)
    client = client_for(app)
    created = client.post(
        f"/commission/applications/{application_id}/reports", headers=chair_headers
    )
    pdf = client.get(f"/reports/{created.json()['id']}/pdf", headers=chair_headers)
    flags = pdf_catalog_flags(pdf.content)
    assert "tr" in flags["lang"]
    assert flags["output_intents"] == "array"
    assert flags["metadata"] == "xref"
    assert flags["struct"] == "xref"
