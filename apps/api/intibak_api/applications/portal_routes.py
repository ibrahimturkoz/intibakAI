from datetime import UTC, datetime
from typing import Annotated, Any, cast
from uuid import UUID

import anyio.from_thread
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from intibak_api.agents.rules import load_rule_table
from intibak_api.applications.schemas import (
    KVKK_LEGAL_BASIS,
    KVKK_NOTICE_VERSION,
    ConsentWrite,
    FeedbackWrite,
)
from intibak_api.applications.service import resolve_user
from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal
from intibak_api.auth.deps import get_current_principal
from intibak_api.auth.routes import get_db
from intibak_api.authz.rbac import Permission, require_permission
from intibak_api.config import Settings
from intibak_api.costs import daily_estimated_usd
from intibak_api.documents.queue import JobQueue, rag_index_job_id
from intibak_api.jobs.runtime import schedule_drain
from intibak_api.models.entities import (
    AuditLog,
    Feedback,
    KvkkAcknowledgement,
    Notification,
    OptionalConsent,
    RegulationRule,
    Role,
    UsageCost,
    User,
)

router = APIRouter(tags=["portal"])
admin_portal_router = APIRouter(prefix="/admin", tags=["admin"])

Current = Annotated[Principal, Depends(get_current_principal)]
Db = Annotated[Session, Depends(get_db)]

KVKK_DRAFT = {
    "status": "taslak",
    "version": KVKK_NOTICE_VERSION,
    "title": "KVKK Aydınlatma Metni (taslak)",
    "legal_basis": KVKK_LEGAL_BASIS,
    "legal_basis_label": "Kanun / hukuki yükümlülük / öğrencinin hakkı",
    "approval": "Hukuk müşaviri / KVKK Komisyonu onayı bekleniyor. Metin taslaktır.",
    "body": (
        "Bu metin taslaktır. Kişisel veriler ders denklik ve intibak başvurusunun yürütülmesi "
        "için işlenir. İşleme dayanağı açık rıza değildir. Başvuru, isteğe bağlı rızaya bağlanmaz. "
        "Açık rıza yalnızca anonim pilot ölçümü ve bildirim gibi isteğe bağlı işler içindir. "
        "Saklama süresi Öğrenci İşleri ve hukuk yazana kadar kilitlenmez."
    ),
}


@router.get("/auth/config")
def auth_config(request: Request) -> dict[str, Any]:
    settings: Settings = request.app.state.settings
    return {
        "auth_mode": settings.auth_mode,
        "demo_mode": settings.demo_mode,
        "sso_ready": False,
        "mfa_required_for_staff": True,
        "pilot_login": "email_mfa",
        "note": (
            "SSO, BT bilgisi gelince acilir. Pilot: kurumsal e-posta + MFA veya gelistirme mock."
        ),
    }


@router.get("/kvkk")
def kvkk_notice() -> dict[str, Any]:
    return KVKK_DRAFT


@router.get("/kvkk/status")
def kvkk_status(principal: Current, db: Db) -> dict[str, object]:
    user = resolve_user(db, principal)
    existing = db.scalar(
        select(KvkkAcknowledgement).where(
            KvkkAcknowledgement.user_id == user.id,
            KvkkAcknowledgement.notice_version == KVKK_NOTICE_VERSION,
        )
    )
    return {
        "acknowledged": existing is not None,
        "status": "taslak",
        "version": KVKK_NOTICE_VERSION,
    }


@router.post("/kvkk/acknowledge")
def acknowledge_kvkk(principal: Current, db: Db) -> dict[str, str]:
    user = resolve_user(db, principal)
    existing = db.scalar(
        select(KvkkAcknowledgement).where(
            KvkkAcknowledgement.user_id == user.id,
            KvkkAcknowledgement.notice_version == KVKK_NOTICE_VERSION,
        )
    )
    if existing is None:
        db.add(
            KvkkAcknowledgement(
                user_id=user.id,
                notice_version=KVKK_NOTICE_VERSION,
                legal_basis=KVKK_LEGAL_BASIS,
            )
        )
        append_audit_log(
            db,
            action="kvkk.notice_acknowledged",
            resource_type="kvkk",
            resource_id=str(user.id),
            actor_user_id=user.id,
            details={"version": KVKK_NOTICE_VERSION, "basis": KVKK_LEGAL_BASIS},
        )
        db.commit()
    return {"status": "acknowledged", "notice": "taslak"}


@router.get("/consents")
def list_consents(principal: Current, db: Db) -> dict[str, Any]:
    user = resolve_user(db, principal)
    rows = db.scalars(select(OptionalConsent).where(OptionalConsent.user_id == user.id)).all()
    granted = {row.purpose: row.granted for row in rows}
    return {
        "required_for_application": False,
        "purposes": {
            "pilot_metrics": granted.get("pilot_metrics", False),
            "notifications": granted.get("notifications", False),
        },
    }


@router.put("/consents")
def write_consent(body: ConsentWrite, principal: Current, db: Db) -> dict[str, Any]:
    user = resolve_user(db, principal)
    row = db.scalar(
        select(OptionalConsent).where(
            OptionalConsent.user_id == user.id, OptionalConsent.purpose == body.purpose
        )
    )
    if row is None:
        row = OptionalConsent(user_id=user.id, purpose=body.purpose, granted=body.granted)
        db.add(row)
    else:
        row.granted = body.granted
    append_audit_log(
        db,
        action="consent.optional_updated",
        resource_type="consent",
        resource_id=str(user.id),
        actor_user_id=user.id,
        details={"purpose": body.purpose, "granted": body.granted},
    )
    db.commit()
    return list_consents(principal, db)


@router.get("/notifications")
def list_notifications(principal: Current, db: Db) -> list[dict[str, Any]]:
    user = resolve_user(db, principal)
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "id": str(row.id),
            "kind": row.kind,
            "title": row.title,
            "body": row.body,
            "application_id": str(row.application_id) if row.application_id else None,
            "read_at": row.read_at.isoformat() if row.read_at else None,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: UUID, principal: Current, db: Db) -> dict[str, str]:
    user = resolve_user(db, principal)
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    row.read_at = datetime.now(UTC)
    db.commit()
    return {"status": "read"}


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def send_feedback(body: FeedbackWrite, principal: Current, db: Db) -> dict[str, str]:
    user = resolve_user(db, principal)
    db.add(Feedback(user_id=user.id, page=body.page, message=body.message))
    append_audit_log(
        db,
        action="feedback.submitted",
        resource_type="feedback",
        actor_user_id=user.id,
        details={"page": body.page},
    )
    db.commit()
    return {"status": "received"}


@admin_portal_router.get("/users")
def list_users(
    _: Annotated[Principal, Depends(require_permission(Permission.USER_ROLE_ASSIGN))],
    db: Db,
) -> list[dict[str, Any]]:
    rows = db.scalars(select(User).where(User.deleted_at.is_(None)).order_by(User.created_at)).all()
    return [
        {
            "id": str(row.id),
            "email": row.email,
            "role": row.role.name,
            "display_name": " ".join(part for part in (row.first_name, row.last_name) if part),
        }
        for row in rows
    ]


@admin_portal_router.get("/rules")
def list_rules(
    request: Request,
    _: Annotated[Principal, Depends(require_permission(Permission.AUDIT_READ))],
    db: Db,
) -> dict[str, Any]:
    table = load_rule_table(settings=request.app.state.settings)
    stored = db.scalars(
        select(RegulationRule)
        .where(RegulationRule.deleted_at.is_(None))
        .order_by(RegulationRule.code, RegulationRule.version)
    ).all()
    return {
        "yaml_version": table.version,
        "defaults": {
            "max_exempt_ects_ratio": table.defaults.max_exempt_ects_ratio,
            "min_content_overlap_ratio": table.defaults.min_content_overlap_ratio,
        },
        "stored": [
            {
                "code": row.code,
                "version": row.version,
                "title": row.title,
                "is_active": row.is_active,
            }
            for row in stored
        ],
    }


@admin_portal_router.get("/audit-logs")
def list_audit(
    _: Annotated[Principal, Depends(require_permission(Permission.AUDIT_READ))],
    db: Db,
) -> list[dict[str, Any]]:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)).all()
    return [
        {
            "id": str(row.id),
            "created_at": row.created_at.isoformat(),
            "action": row.action,
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
            "actor_user_id": str(row.actor_user_id) if row.actor_user_id else None,
        }
        for row in rows
    ]


@admin_portal_router.get("/health")
def admin_health(
    request: Request,
    _: Annotated[Principal, Depends(require_permission(Permission.AUDIT_READ))],
    db: Db,
) -> dict[str, Any]:
    settings: Settings = request.app.state.settings
    db.execute(select(Role).limit(1))
    return {
        "status": "ok",
        "app_env": settings.app_env,
        "auth_mode": settings.auth_mode,
        "llm_provider": settings.llm_provider,
        "storage_backend": settings.storage_backend,
        "mail_backend": settings.mail_backend,
        "smtp_configured": bool(settings.smtp_host),
        "synthetic_ui": settings.app_env != "production",
    }


@admin_portal_router.post("/rag/reindex", status_code=status.HTTP_202_ACCEPTED)
def reindex_catalog(
    request: Request,
    background: BackgroundTasks,
    _: Annotated[Principal, Depends(require_permission(Permission.AUDIT_READ))],
) -> dict[str, str]:
    queue = cast(JobQueue, request.app.state.job_queue)
    try:
        anyio.from_thread.run(queue.enqueue_rag_index)
    except Exception:
        pass
    background.add_task(schedule_drain, request.app)
    return {"job_id": rag_index_job_id(), "status": "queued"}


@admin_portal_router.get("/costs")
def list_costs(
    _: Annotated[Principal, Depends(require_permission(Permission.AUDIT_READ))],
    db: Db,
    request: Request,
) -> dict[str, Any]:
    settings: Settings = request.app.state.settings
    rows = db.scalars(select(UsageCost).order_by(UsageCost.created_at.desc()).limit(100)).all()
    return {
        "daily_estimated_usd": daily_estimated_usd(db),
        "daily_limit": settings.llm_daily_cost_limit,
        "limit_note": "Md. 37 boş; tavan config değeridir, Azure bütçe sayısı değildir.",
        "items": [
            {
                "application_id": str(row.application_id),
                "kind": row.kind,
                "units": row.units,
                "unit_name": row.unit_name,
                "estimated_usd": float(row.estimated_usd),
                "provider": row.provider,
            }
            for row in rows
        ],
    }
