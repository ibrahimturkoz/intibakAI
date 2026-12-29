from typing import Annotated, cast
from uuid import UUID

import anyio.from_thread
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from intibak_api.applications.service import assert_can_read, load_application
from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal
from intibak_api.auth.routes import get_db
from intibak_api.authz.rbac import Permission, require_any_permission, require_permission
from intibak_api.config import Settings
from intibak_api.documents.queue import JobQueue
from intibak_api.reports.schemas import PublicVerifyOut, PublicVerifyUploadOut, ReportOut
from intibak_api.reports.service import (
    assert_can_read_report,
    create_report_job,
    generate_report_artifacts,
    latest_reports,
    load_report,
    public_status,
    report_out,
    verify_stored_report,
    verify_uploaded_pdf,
)
from intibak_api.storage.base import ObjectStorage

router = APIRouter(tags=["reports"])
public_router = APIRouter(tags=["report-verify"])

CanReview = Annotated[Principal, Depends(require_permission(Permission.APPLICATION_REVIEW))]
CanRead = Annotated[
    Principal,
    Depends(
        require_any_permission(
            Permission.APPLICATION_READ_OWN,
            Permission.APPLICATION_REVIEW,
            Permission.FACULTY_REPORT_READ,
        )
    ),
]
Db = Annotated[Session, Depends(get_db)]

_PDF_MAGIC = b"%PDF"
_MAX_VERIFY_BYTES = 5 * 1024 * 1024


def _settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def _storage(request: Request) -> ObjectStorage:
    return cast(ObjectStorage, request.app.state.storage)


def _enqueue_or_generate(request: Request, db: Session, report_id: UUID) -> None:
    settings = _settings(request)
    if settings.app_env == "development":
        # Tests and local demo run without a guaranteed Redis worker.
        generate_report_artifacts(db, _storage(request), settings, report_id)
        return
    queue = cast(JobQueue, request.app.state.job_queue)
    try:
        anyio.from_thread.run(queue.enqueue_report, report_id)
    except Exception:
        # Report row stays pending; recovery/retry can generate later.
        return


@router.post("/commission/applications/{application_id}/reports")
def create_report(
    application_id: UUID, request: Request, principal: CanReview, db: Db
) -> ReportOut:
    application = load_application(db, application_id)
    row = create_report_job(db, principal, application, _settings(request))
    _enqueue_or_generate(request, db, row.id)
    return report_out(load_report(db, row.id))


@router.get("/applications/{application_id}/reports")
def list_reports(application_id: UUID, principal: CanRead, db: Db) -> list[ReportOut]:
    application = load_application(db, application_id)
    if principal.role == "student":
        assert_can_read(db, principal, application)
    return [report_out(row) for row in latest_reports(db, application_id)]


@router.get("/reports/{report_id}")
def get_report(report_id: UUID, principal: CanRead, db: Db) -> ReportOut:
    row = load_report(db, report_id)
    assert_can_read_report(db, principal, row)
    return report_out(row)


def _download(
    report_id: UUID,
    request: Request,
    principal: Principal,
    db: Session,
    *,
    kind: str,
) -> Response:
    row = load_report(db, report_id)
    assert_can_read_report(db, principal, row)
    if row.status != "ready":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="report_not_ready")
    key = row.storage_key if kind == "pdf" else row.excel_storage_key
    if not key:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    data = _storage(request).get(key)
    user_id = principal.user_id
    append_audit_log(
        db,
        action="report.downloaded",
        resource_type="report",
        resource_id=str(row.id),
        actor_user_id=user_id,
        details={"kind": kind, "version": row.version},
    )
    db.commit()
    media = (
        "application/pdf"
        if kind == "pdf"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"intibak-rapor-{row.id}.{kind if kind == 'pdf' else 'xlsx'}"
    return Response(
        content=data,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/reports/{report_id}/pdf")
def download_pdf(report_id: UUID, request: Request, principal: CanRead, db: Db) -> Response:
    return _download(report_id, request, principal, db, kind="pdf")


@router.get("/reports/{report_id}/xlsx")
def download_xlsx(report_id: UUID, request: Request, principal: CanRead, db: Db) -> Response:
    return _download(report_id, request, principal, db, kind="xlsx")


@public_router.get("/public/reports/{report_id}")
def public_report(report_id: UUID, request: Request, db: Db) -> PublicVerifyOut:
    row = load_report(db, report_id)
    digest = row.content_sha256 if row.status == "ready" else None
    return PublicVerifyOut(
        report_id=row.id,
        content_sha256=digest,
        status=verify_stored_report(row, _storage(request), _settings(request))
        if row.status == "ready"
        else public_status(row),
    )


@public_router.post("/public/reports/{report_id}/verify")
async def public_verify_upload(report_id: UUID, request: Request, db: Db) -> PublicVerifyUploadOut:
    row = load_report(db, report_id)
    data = await request.body()
    if not data.startswith(_PDF_MAGIC) or len(data) > _MAX_VERIFY_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="invalid_pdf")
    status_label, matches = verify_uploaded_pdf(row, data, _storage(request), _settings(request))
    digest = row.content_sha256 if row.status == "ready" else None
    return PublicVerifyUploadOut(
        report_id=row.id,
        content_sha256=digest,
        status=status_label,
        matches=matches,
    )
