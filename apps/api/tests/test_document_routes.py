from pathlib import Path
from uuid import UUID

from intibak_api.models.entities import AuditLog, Document
from sqlalchemy import select

from auth_helpers import bearer_for, client_for, create_user, make_local_app
from doc_helpers import create_application, make_doc_app, session_of

PDF_BODY = {"content_type": "application/pdf", "size_bytes": 1000}


def test_upload_url_issues_scoped_presigned_post(tmp_path: Path) -> None:
    app, storage = make_doc_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    application_id = create_application(app, student)
    response = client_for(app).post(
        f"/applications/{application_id}/documents/upload-url",
        json=PDF_BODY,
        headers=bearer_for(app, student),
    )
    assert response.status_code == 201
    body = response.json()
    key = body["fields"]["key"]
    assert key == f"incoming/{body['document_id']}"
    assert storage.presigned == [key]
    with session_of(app) as db:
        document = db.get(Document, UUID(body["document_id"]))
        assert document is not None
        assert document.status == "pending_upload"
        assert document.scan_status == "pending"
        actions = db.scalars(select(AuditLog.action)).all()
        assert "document.upload_url_issued" in actions


def test_upload_url_enforces_size_quota_and_draft(tmp_path: Path) -> None:
    app, _ = make_doc_app(tmp_path, quota_max_files_per_user=1, upload_max_bytes=5000)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    application_id = create_application(app, student)
    submitted_id = create_application(app, student, status="submitted")
    client, headers = client_for(app), bearer_for(app, student)
    url = f"/applications/{application_id}/documents/upload-url"

    too_big = client.post(url, json={**PDF_BODY, "size_bytes": 5001}, headers=headers)
    assert too_big.status_code == 413
    bad_type = client.post(url, json={**PDF_BODY, "content_type": "text/html"}, headers=headers)
    assert bad_type.status_code == 422
    assert client.post(url, json=PDF_BODY, headers=headers).status_code == 201
    over_quota = client.post(url, json=PDF_BODY, headers=headers)
    assert over_quota.status_code == 409
    assert over_quota.json()["detail"] == "quota_exceeded"
    locked = client.post(
        f"/applications/{submitted_id}/documents/upload-url", json=PDF_BODY, headers=headers
    )
    assert locked.json()["detail"] == "application_not_editable"


def test_student_cannot_touch_another_students_documents(tmp_path: Path) -> None:
    app, _ = make_doc_app(tmp_path)
    owner = create_user(app, "a@ogr.bartin.edu.tr", "student")
    other = create_user(app, "b@ogr.bartin.edu.tr", "student")
    reviewer = create_user(app, "m@bartin.edu.tr", "commission_member")
    application_id = create_application(app, owner)
    client = client_for(app)

    upload = client.post(
        f"/applications/{application_id}/documents/upload-url",
        json=PDF_BODY,
        headers=bearer_for(app, other),
    )
    assert upload.status_code == 404
    document_id = client.post(
        f"/applications/{application_id}/documents/upload-url",
        json=PDF_BODY,
        headers=bearer_for(app, owner),
    ).json()["document_id"]

    stranger = client.get(f"/documents/{document_id}", headers=bearer_for(app, other))
    assert stranger.status_code == 404
    own = client.get(f"/documents/{document_id}", headers=bearer_for(app, owner))
    assert own.status_code == 200
    assert own.json()["status"] == "pending_upload"
    review = client.get(f"/documents/{document_id}", headers=bearer_for(app, reviewer))
    assert review.status_code == 200


def test_upload_url_uses_local_dev_endpoint(tmp_path: Path) -> None:
    app = make_local_app(tmp_path, storage_path=str(tmp_path / "files"))
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    application_id = create_application(app, student)
    response = client_for(app).post(
        f"/applications/{application_id}/documents/upload-url",
        json=PDF_BODY,
        headers=bearer_for(app, student),
    )
    assert response.status_code == 201
    document_id = response.json()["document_id"]
    assert response.json()["upload_url"] == f"/documents/{document_id}/local-upload"
