"""Persist, generate and invalidate system report copies. Official files stay in YÖD-0006."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from intibak_api.applications.schemas import AI_DISCLAIMER
from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal
from intibak_api.authz.rbac import Permission, has_permission
from intibak_api.config import Settings
from intibak_api.documents.routes import current_user
from intibak_api.models.entities import Application, Report, User
from intibak_api.reports.excel import render_report_xlsx
from intibak_api.reports.integrity import qr_png, sha256_hex, sign_report, signature_matches
from intibak_api.reports.invalidate import (
    PENDING,
    READY,
    SUPERSEDED,
    invalidate_application_reports,
)
from intibak_api.reports.language import DEMO_MARK
from intibak_api.reports.pdf import render_report_pdf
from intibak_api.reports.schemas import ReportOut
from intibak_api.reports.snapshot import ReportBuildError, build_report_snapshot
from intibak_api.storage.base import SYSTEM_COPY_PREFIX, ObjectStorage

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
FAILED = "failed"
PUBLIC_STATUS = {
    READY: "gecerli",
    SUPERSEDED: "iptal",
    PENDING: "hazirlaniyor",
    FAILED: "gecersiz",
}


def pdf_key(report_id: UUID) -> str:
    return f"{SYSTEM_COPY_PREFIX}reports/{report_id}.pdf"


def excel_key(report_id: UUID) -> str:
    return f"{SYSTEM_COPY_PREFIX}reports/{report_id}.xlsx"


def report_out(row: Report) -> ReportOut:
    return ReportOut(
        id=row.id,
        application_id=row.application_id,
        version=row.version,
        status=row.status,
        content_sha256=row.content_sha256,
        created_at=row.created_at,
        copy_scope=row.copy_scope,
        official_archive=row.official_archive,
        ai_disclaimer=AI_DISCLAIMER,
    )


def resolve_user(db: Session, principal: Principal) -> User:
    user = current_user(db, principal)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required"
        )
    return user


def load_application(db: Session, application_id: UUID) -> Application:
    application = db.scalar(
        select(Application)
        .options(
            selectinload(Application.documents),
            selectinload(Application.decisions),
            selectinload(Application.matches),
            selectinload(Application.user),
            selectinload(Application.reports),
        )
        .where(Application.id == application_id)
    )
    if application is None or application.deleted_at is not None:
        raise _NOT_FOUND
    return application


def load_report(db: Session, report_id: UUID) -> Report:
    row = db.get(Report, report_id)
    if row is None or row.deleted_at is not None:
        raise _NOT_FOUND
    return row


def assert_can_read_report(db: Session, principal: Principal, report: Report) -> None:
    application = load_application(db, report.application_id)
    user = resolve_user(db, principal)
    if has_permission(principal.role, Permission.APPLICATION_REVIEW):
        return
    if has_permission(principal.role, Permission.FACULTY_REPORT_READ):
        return
    if application.user_id != user.id:
        raise _NOT_FOUND
    if not has_permission(principal.role, Permission.APPLICATION_READ_OWN):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


def next_version(db: Session, application_id: UUID) -> int:
    versions = db.scalars(
        select(Report.version).where(Report.application_id == application_id)
    ).all()
    return (max(versions) if versions else 0) + 1


def create_report_job(
    db: Session, principal: Principal, application: Application, settings: Settings
) -> Report:
    if not has_permission(principal.role, Permission.APPLICATION_REVIEW):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    if application.status != "decided":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="decision_required")
    try:
        snapshot = build_report_snapshot(application)
    except ReportBuildError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if settings.demo_mode:
        snapshot["demo_mark"] = DEMO_MARK
        snapshot["title"] = f"DEMO - {snapshot['title']}"
    user = resolve_user(db, principal)
    invalidate_application_reports(db, application)
    row = Report(
        application_id=application.id,
        generated_by_user_id=user.id,
        version=next_version(db, application.id),
        status=PENDING,
        snapshot_payload=snapshot,
        copy_scope="system_copy",
        official_archive="YOD-0006",
        retention_expires_at=None,
    )
    if settings.report_copy_retention_days is not None:
        # Days stay unused until Student Affairs/legal write a duration.
        row.retention_expires_at = None
    db.add(row)
    db.flush()
    append_audit_log(
        db,
        action="report.requested",
        resource_type="report",
        resource_id=str(row.id),
        actor_user_id=user.id,
        details={"application_id": str(application.id), "version": row.version},
    )
    db.commit()
    db.refresh(row)
    return row


def generate_report_artifacts(
    db: Session, storage: ObjectStorage, settings: Settings, report_id: UUID
) -> Report:
    row = load_report(db, report_id)
    if row.status == SUPERSEDED:
        return row
    snapshot = row.snapshot_payload or {}
    try:
        pdf = render_report_pdf(snapshot, qr_png(settings, row.id))
        xlsx = render_report_xlsx(snapshot)
        digest = sha256_hex(pdf)
        signature = sign_report(settings, row.id, digest, row.version)
        pdf_storage = pdf_key(row.id)
        xlsx_storage = excel_key(row.id)
        storage.put(pdf_storage, pdf, "application/pdf")
        storage.put(
            xlsx_storage,
            xlsx,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        row.storage_key = pdf_storage
        row.excel_storage_key = xlsx_storage
        row.content_sha256 = digest
        row.server_signature = signature
        row.status = READY
        db.commit()
        db.refresh(row)
        return row
    except Exception:
        row.status = FAILED
        db.commit()
        raise


def public_status(row: Report) -> str:
    return PUBLIC_STATUS.get(row.status, "gecersiz")


def verify_stored_report(row: Report, storage: ObjectStorage, settings: Settings) -> str:
    if row.status != READY or not row.storage_key or not row.content_sha256:
        return public_status(row)
    if not storage.exists(row.storage_key):
        return "gecersiz"
    data = storage.get(row.storage_key)
    digest = sha256_hex(data)
    if digest != row.content_sha256:
        return "gecersiz"
    if not row.server_signature or not signature_matches(
        settings, row.id, digest, row.version, row.server_signature
    ):
        return "gecersiz"
    return "gecerli"


def verify_uploaded_pdf(
    row: Report, uploaded: bytes, storage: ObjectStorage, settings: Settings
) -> tuple[str, bool]:
    status_label = verify_stored_report(row, storage, settings)
    matches = sha256_hex(uploaded) == (row.content_sha256 or "")
    if not matches:
        return "gecersiz", False
    return status_label, status_label == "gecerli"


def latest_reports(db: Session, application_id: UUID) -> list[Report]:
    return list(
        db.scalars(
            select(Report)
            .where(Report.application_id == application_id)
            .where(Report.deleted_at.is_(None))
            .order_by(Report.version.desc())
        ).all()
    )


def application_with_reports(db: Session, application_id: UUID) -> Application:
    application = db.scalar(
        select(Application)
        .options(selectinload(Application.reports), selectinload(Application.decisions))
        .where(Application.id == application_id)
    )
    if application is None or application.deleted_at is not None:
        raise _NOT_FOUND
    return application
