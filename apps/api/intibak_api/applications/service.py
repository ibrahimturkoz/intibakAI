"""Student and commission workflow. AI output is stored as a suggestion only."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from intibak_api.agents.graph import recommend
from intibak_api.agents.schemas import CaseInput
from intibak_api.agents.scope import OutOfDefaultFlowError, assert_default_flow
from intibak_api.applications.schemas import (
    AI_DISCLAIMER,
    ApplicationDetail,
    ApplicationSummary,
    DecisionOut,
    DecisionWrite,
    DraftPatch,
    ExceptionWrite,
)
from intibak_api.applications.synthetic import (
    catalog_payload,
    default_payload,
    missing_turkish,
    synthetic_payload,
)
from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal
from intibak_api.authz.rbac import Permission, has_permission
from intibak_api.config import Settings
from intibak_api.costs import daily_limit_reached, estimate_tokens, record_usage
from intibak_api.documents.routes import current_user
from intibak_api.documents.schemas import DocumentOut
from intibak_api.llm.base import LLMProvider
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.models.entities import Application, Decision, Match, Notification, User
from intibak_api.reports.invalidate import invalidate_application_reports
from intibak_api.retention.anonymize import schedule_retention

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
EDITABLE = frozenset({"draft"})
IN_FLIGHT = frozenset({"queued", "processing"})
PENDING_REVIEW = frozenset({"submitted", "in_review", "awaiting_commission"})
UNDOABLE = PENDING_REVIEW | IN_FLIGHT
LOCKED = frozenset({"decided"})


def _now() -> datetime:
    return datetime.now(UTC)


def resolve_user(db: Session, principal: Principal) -> User:
    user = current_user(db, principal)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required"
        )
    return user


def notify(
    db: Session,
    *,
    user_id: UUID,
    title: str,
    body: str,
    kind: str,
    application_id: UUID | None = None,
) -> None:
    db.add(
        Notification(
            user_id=user_id,
            application_id=application_id,
            kind=kind,
            title=title,
            body=body,
        )
    )


def notify_reviewers(db: Session, application_id: UUID, title: str, body: str) -> None:
    reviewers = db.scalars(select(User).where(User.deleted_at.is_(None))).all()
    for user in reviewers:
        if user.role.name in {"commission_member", "commission_chair"}:
            notify(
                db,
                user_id=user.id,
                title=title,
                body=body,
                kind="review",
                application_id=application_id,
            )


def load_application(db: Session, application_id: UUID) -> Application:
    application = db.scalar(
        select(Application)
        .options(
            selectinload(Application.documents),
            selectinload(Application.decisions),
            selectinload(Application.matches),
            selectinload(Application.user),
        )
        .where(Application.id == application_id)
    )
    if application is None or application.deleted_at is not None:
        raise _NOT_FOUND
    return application


def assert_can_read(db: Session, principal: Principal, application: Application) -> User:
    user = resolve_user(db, principal)
    if has_permission(principal.role, Permission.APPLICATION_REVIEW):
        return user
    if application.user_id != user.id:
        raise _NOT_FOUND
    if not has_permission(principal.role, Permission.APPLICATION_READ_OWN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
        )
    return user


def assert_owner_draft(db: Session, principal: Principal, application: Application) -> User:
    user = resolve_user(db, principal)
    if application.user_id != user.id:
        raise _NOT_FOUND
    if application.status not in EDITABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="application_not_editable")
    return user


def summary_of(application: Application) -> ApplicationSummary:
    return ApplicationSummary(
        id=application.id,
        application_type=application.application_type,
        status=application.status,
        missing_docs=application.missing_docs,
        submitted_at=application.submitted_at,
        decided_at=application.decided_at,
        created_at=application.created_at,
        updated_at=application.updated_at,
    )


def _decision_out(row: Decision) -> DecisionOut:
    return DecisionOut(
        id=row.id,
        source_course_code=row.source_course_code,
        source_course_name=row.source_course_name,
        target_course_code=row.target_course_code,
        target_course_name=row.target_course_name,
        outcome=row.outcome,
        rationale=row.rationale,
        ai_suggested=row.ai_suggested,
        exception_kind=row.exception_kind,
        undone_at=row.undone_at,
        created_at=row.created_at,
    )


def _next_step(application: Application) -> str:
    if application.status == "draft":
        return "Taslağı tamamlayıp gönderin. Açık rıza gerekmez."
    if application.status in IN_FLIGHT:
        return "Başvuru sıraya alındı. Ön inceleme önerisi hazırlanıyor; karar kilitlenmez."
    if application.status in PENDING_REVIEW:
        return "Ön inceleme komisyonda. Yapay zeka önerisi karar değildir."
    if application.status == "decided":
        return "Komisyon işlemi kaydedildi. Sonuçları durum ekranından izleyin."
    if application.status == "withdrawn":
        return "Başvuru geri çekildi. Yeni taslak açabilirsiniz."
    return "Durumu komisyon inceler."


_PENDING_COMMISSION = "komisyon karari bekleniyor"
_REVIEWING_COMMISSION = "komisyon inceliyor"
_RECORDED_COMMISSION = "komisyon islemi kaydedildi"


def _commission_status_of(application: Application) -> str:
    if application.status == "decided":
        return _RECORDED_COMMISSION
    if application.status == "in_review":
        return _REVIEWING_COMMISSION
    return _PENDING_COMMISSION


def _live_recommendation(
    payload: dict[str, Any] | None, commission_status: str
) -> dict[str, Any] | None:
    """Keep the stored AI snapshot; expose the current commission status on read."""
    if payload is None:
        return None
    live = dict(payload)
    live["commission_status"] = commission_status
    summary = str(live.get("summary") or "")
    if commission_status != _PENDING_COMMISSION and _PENDING_COMMISSION in summary:
        live["summary"] = summary.replace(_PENDING_COMMISSION, commission_status)
    return live


def detail_of(application: Application) -> ApplicationDetail:
    documents = [
        DocumentOut.of(document)
        for document in application.documents
        if document.deleted_at is None
    ]
    decisions = [
        _decision_out(row)
        for row in sorted(application.decisions, key=lambda item: item.created_at)
        if row.deleted_at is None
    ]
    commission_status = _commission_status_of(application)
    return ApplicationDetail(
        **summary_of(application).model_dump(),
        draft_payload=application.draft_payload or {},
        recommendation=_live_recommendation(application.recommendation_payload, commission_status),
        review_flags=list(application.review_flags or []),
        documents=documents,
        decisions=decisions,
        commission_status=commission_status,
        next_step=_next_step(application),
    )


def create_application(db: Session, principal: Principal, application_type: str) -> Application:
    try:
        kind = assert_default_flow(application_type)
    except OutOfDefaultFlowError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    user = resolve_user(db, principal)
    payload = default_payload(kind)
    application = Application(
        user_id=user.id,
        target_program_id=user.program_id,
        status="draft",
        application_type=kind,
        draft_payload=payload,
        missing_docs=missing_turkish(payload),
        review_flags=["eksik_evrak", "elle_kontrol"] if missing_turkish(payload) else [],
    )
    db.add(application)
    db.flush()
    append_audit_log(
        db,
        action="application.created",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=user.id,
        details={"application_type": kind},
    )
    db.commit()
    db.refresh(application)
    return application


def patch_draft(
    db: Session,
    principal: Principal,
    application: Application,
    body: DraftPatch,
    *,
    demo_mode: bool = False,
) -> Application:
    user = assert_owner_draft(db, principal, application)
    if body.application_type:
        try:
            application.application_type = assert_default_flow(body.application_type)
        except OutOfDefaultFlowError as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if body.synthetic_case_id:
        try:
            application.draft_payload = synthetic_payload(
                body.synthetic_case_id, application.application_type
            )
        except KeyError as exc:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, detail="synthetic_case_not_found"
            ) from exc
    elif demo_mode:
        source = body.draft_payload or application.draft_payload or {}
        application.draft_payload = catalog_payload(
            source.get("case_id"), application.application_type
        )
    elif body.draft_payload is not None:
        payload = dict(body.draft_payload)
        payload["application_type"] = application.application_type
        payload["degree_level"] = payload.get("degree_level") or "bachelor"
        if payload.get("source_courses"):
            payload = _validated_case(payload, str(application.id))
        else:
            payload = {}
        application.draft_payload = payload
    application.missing_docs = missing_turkish(application.draft_payload or {})
    flags = list(application.review_flags or [])
    if application.missing_docs:
        flags = sorted(set([*flags, "eksik_evrak", "elle_kontrol"]))
    application.review_flags = flags
    application.updated_at = _now()
    append_audit_log(
        db,
        action="application.draft_saved",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=user.id,
        details={"missing_docs": application.missing_docs},
    )
    db.commit()
    db.refresh(application)
    return application


def _validated_case(payload: dict[str, Any], fallback_id: str) -> dict[str, Any]:
    """Schema-check student-supplied drafts and drop commission-only fields."""
    candidate = dict(payload)
    candidate["case_id"] = candidate.get("case_id") or fallback_id
    candidate.setdefault("target_program_ects", 240)
    try:
        case = CaseInput.model_validate(candidate)
    except ValidationError as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, detail="invalid_draft_payload"
        ) from exc
    cleaned = case.model_dump(exclude_unset=True)
    cleaned["case_id"] = case.case_id
    for mapping in cleaned["requested_maps"]:
        mapping.pop("commission_merge_rationale", None)
        mapping.pop("commission_multi_target_rationale", None)
    return cleaned


def _case_payload(application: Application) -> dict[str, Any]:
    payload = dict(application.draft_payload or {})
    if not payload.get("source_courses"):
        payload = default_payload(application.application_type)
    payload["case_id"] = payload.get("case_id") or str(application.id)
    payload["application_type"] = application.application_type
    payload.setdefault("degree_level", "bachelor")
    payload.setdefault("target_program_ects", 240)
    payload.setdefault("requested_maps", [])
    payload.setdefault("target_courses", [])
    return payload


def submit_application(
    db: Session,
    principal: Principal,
    application: Application,
    settings: Settings,
    idempotency_key: str | None,
) -> Application:
    user = resolve_user(db, principal)
    if application.user_id != user.id:
        raise _NOT_FOUND
    if (
        idempotency_key
        and application.submit_key == idempotency_key
        and application.status != "draft"
    ):
        return application
    if application.status != "draft":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_submitted")
    start = _now().replace(hour=0, minute=0, second=0, microsecond=0)
    submitted_today = db.scalar(
        select(func.count())
        .select_from(Application)
        .where(Application.user_id == user.id)
        .where(Application.submitted_at >= start)
        .where(Application.deleted_at.is_(None))
    )
    if int(submitted_today or 0) >= settings.quota_max_submits_per_user_day:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="submit_quota_exceeded")
    if settings.demo_mode:
        application.draft_payload = catalog_payload(
            (application.draft_payload or {}).get("case_id"), application.application_type
        )
    payload = _validated_case(_case_payload(application), str(application.id))
    try:
        assert_default_flow(
            str(payload["application_type"]), degree_level=payload.get("degree_level")
        )
    except OutOfDefaultFlowError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    missing = missing_turkish(payload)
    flags = list(application.review_flags or [])
    if missing:
        flags = sorted(set([*flags, "eksik_evrak", "elle_kontrol"]))
    application.draft_payload = payload
    application.review_flags = flags
    application.missing_docs = missing
    application.status = "queued"
    application.submitted_at = _now()
    application.submit_key = idempotency_key
    application.decided_at = None
    application.recommendation_payload = None
    notify(
        db,
        user_id=user.id,
        title="Başvurunuz sıraya alındı",
        body="Ön inceleme kuyrukta. Nihai karar komisyonundur.",
        kind="submitted",
        application_id=application.id,
    )
    if missing:
        notify(
            db,
            user_id=user.id,
            title="Eksik evrak / elle kontrol",
            body="Onaylı Türkçe içerik yok. Başvuru durmadı; ön inceleme komisyona iletildi.",
            kind="missing_docs",
            application_id=application.id,
        )
    append_audit_log(
        db,
        action="application.queued",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=user.id,
        details={"missing_docs": missing},
    )
    db.commit()
    db.refresh(application)
    return application


def finish_recommendation(
    db: Session,
    application: Application,
    settings: Settings,
    *,
    llm: LLMProvider | None = None,
) -> Application:
    payload = _case_payload(application)
    provider: LLMProvider = llm or MockLLMProvider()
    if daily_limit_reached(db, settings):
        provider = MockLLMProvider()
    recommendation = recommend(payload, settings=settings, llm=provider)
    dumped = recommendation.model_dump()
    if dumped.get("final_decision") is not None or dumped.get("kind") != "oneri":
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="recommendation_must_remain_suggestion",
        )
    flags = list(recommendation.flags)
    missing = missing_turkish(payload) or "eksik_evrak" in flags
    if missing:
        flags = sorted(set([*flags, "eksik_evrak", "elle_kontrol"]))
    application.draft_payload = payload
    application.recommendation_payload = dumped
    application.review_flags = flags
    application.missing_docs = missing
    application.status = "awaiting_commission"
    application.decided_at = None
    _replace_matches(db, application, dumped)
    record_usage(
        db,
        application_id=application.id,
        kind="llm",
        units=estimate_tokens(str(payload)),
        unit_name="token_est",
        provider=getattr(provider, "name", "mock"),
        settings=settings,
    )
    notify(
        db,
        user_id=application.user_id,
        title="Ön inceleme önerisi hazır",
        body="AI önerisi hazır. Nihai karar komisyonundur.",
        kind="recommendation_ready",
        application_id=application.id,
    )
    notify_reviewers(
        db,
        application.id,
        "Yeni başvuru incelemede",
        "AI önerisi hazır. Karar kilitlenmedi; komisyon onayına gider.",
    )
    append_audit_log(
        db,
        action="application.submitted",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=application.user_id,
        details={"missing_docs": missing, "kind": "oneri"},
    )
    db.commit()
    db.refresh(application)
    return application


def _replace_matches(db: Session, application: Application, recommendation: dict[str, Any]) -> None:
    for existing in list(application.matches):
        existing.deleted_at = _now()
    payload = application.draft_payload or {}
    source_names = {
        course["code"]: course.get("name", course["code"])
        for course in payload.get("source_courses", [])
    }
    target_names = {
        course["code"]: course.get("name", course["code"])
        for course in payload.get("target_courses", [])
    }
    for item in recommendation.get("items", []):
        source_codes = item.get("source_codes") or []
        source_code = "+".join(source_codes) or "?"
        source_name = (
            " + ".join(source_names.get(code, code) for code in source_codes) or source_code
        )
        target_code = str(item.get("target_code") or "")
        signals = item.get("signals") or {}
        db.add(
            Match(
                application_id=application.id,
                source_course_code=source_code[:64],
                source_course_name=source_name[:255],
                target_course_code=target_code[:64],
                target_course_name=str(target_names.get(target_code, target_code))[:255],
                content_score=signals.get("combined"),
            )
        )


def undo_submit(db: Session, principal: Principal, application: Application) -> Application:
    user = resolve_user(db, principal)
    if application.user_id != user.id:
        raise _NOT_FOUND
    if application.status not in UNDOABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="cannot_undo")
    live_decisions = [
        row for row in application.decisions if row.deleted_at is None and row.undone_at is None
    ]
    if live_decisions:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="commission_already_acted")
    application.status = "draft"
    application.submitted_at = None
    application.submit_key = None
    application.recommendation_payload = None
    notify(
        db,
        user_id=user.id,
        title="Gönderim geri alındı",
        body="Başvuru yeniden taslak. Değişiklik yapıp tekrar gönderebilirsiniz.",
        kind="undo",
        application_id=application.id,
    )
    append_audit_log(
        db,
        action="application.undo_submit",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=user.id,
    )
    db.commit()
    db.refresh(application)
    return application


def _names_for(
    application: Application, source_codes: list[str], target_code: str
) -> tuple[str, str]:
    payload = application.draft_payload or {}
    source_names = {
        course["code"]: course.get("name", course["code"])
        for course in payload.get("source_courses", [])
    }
    target_names = {
        course["code"]: course.get("name", course["code"])
        for course in payload.get("target_courses", [])
    }
    source_name = " + ".join(source_names.get(code, code) for code in source_codes)
    return source_name[:255], str(target_names.get(target_code, target_code))[:255]


def record_decision(
    db: Session, principal: Principal, application: Application, body: DecisionWrite
) -> Decision:
    if application.status not in PENDING_REVIEW | {"decided"}:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="not_in_review")
    user = resolve_user(db, principal)
    source_name, target_name = _names_for(application, body.source_codes, body.target_code)
    if body.target_course_name:
        target_name = body.target_course_name
    row = Decision(
        application_id=application.id,
        reviewer_user_id=user.id,
        source_course_code="+".join(body.source_codes)[:64],
        source_course_name=source_name,
        target_course_code=body.target_code,
        target_course_name=target_name,
        outcome=body.outcome,
        rationale=body.rationale,
        ai_suggested=False,
    )
    db.add(row)
    application.status = "in_review"
    application.decided_at = None
    invalidate_application_reports(db, application)
    append_audit_log(
        db,
        action="commission.decision_recorded",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=user.id,
        details={"outcome": body.outcome, "target_code": body.target_code, "ai_suggested": False},
    )
    notify(
        db,
        user_id=application.user_id,
        title="Komisyon satırı güncelledi",
        body="Bir ders satırı için komisyon işlemi kaydedildi. Nihai kapanış ayrıca yapılır.",
        kind="decision",
        application_id=application.id,
    )
    db.commit()
    db.refresh(row)
    return row


def record_exception(
    db: Session, principal: Principal, application: Application, body: ExceptionWrite
) -> Decision:
    if application.status not in PENDING_REVIEW | {"decided"}:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="not_in_review")
    rationale = body.rationale.strip()
    if len(rationale) < 8:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="rationale_required")
    if body.kind == "merge" and len(body.source_codes) < 3:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, detail="merge_needs_three_sources"
        )
    if body.kind == "multi_target" and (len(body.source_codes) < 1 or len(body.target_codes) < 2):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="multi_target_incomplete")
    user = resolve_user(db, principal)
    source_codes = body.source_codes or ["ISTISNA"]
    target_code = (body.target_codes[0] if body.target_codes else "ISTISNA")[:64]
    source_name, target_name = _names_for(application, source_codes, target_code)
    row = Decision(
        application_id=application.id,
        reviewer_user_id=user.id,
        source_course_code="+".join(source_codes)[:64],
        source_course_name=source_name,
        target_course_code=target_code,
        target_course_name=target_name,
        outcome="istisna",
        rationale=rationale,
        ai_suggested=False,
        exception_kind=body.kind,
    )
    db.add(row)
    application.status = "in_review"
    flags = list(application.review_flags or [])
    flags.append(f"istisna:{body.kind}")
    application.review_flags = flags
    invalidate_application_reports(db, application)
    append_audit_log(
        db,
        action="commission.exception_recorded",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=user.id,
        details={"kind": body.kind},
    )
    db.commit()
    db.refresh(row)
    return row


def undo_decision(db: Session, principal: Principal, application: Application) -> Application:
    user = resolve_user(db, principal)
    live = [
        row for row in application.decisions if row.deleted_at is None and row.undone_at is None
    ]
    if not live:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="nothing_to_undo")
    last = sorted(live, key=lambda item: item.created_at)[-1]
    last.undone_at = _now()
    remaining = [row for row in live if row.id != last.id]
    application.status = "in_review" if remaining else "awaiting_commission"
    application.decided_at = None
    invalidate_application_reports(db, application)
    append_audit_log(
        db,
        action="commission.decision_undone",
        resource_type="decision",
        resource_id=str(last.id),
        actor_user_id=user.id,
    )
    db.commit()
    db.refresh(application)
    return application


def finalize_application(
    db: Session,
    principal: Principal,
    application: Application,
    retention_days: int | None = None,
) -> Application:
    if not has_permission(principal.role, Permission.DECISION_APPROVE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    live = [
        row
        for row in application.decisions
        if row.deleted_at is None and row.undone_at is None and row.exception_kind is None
    ]
    if not live:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="decision_required")
    if any(row.ai_suggested for row in live):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="ai_output_cannot_finalize")
    user = resolve_user(db, principal)
    application.status = "decided"
    application.decided_at = _now()
    if retention_days is not None:
        schedule_retention(application, application.decided_at, retention_days)
    notify(
        db,
        user_id=application.user_id,
        title="Komisyon incelemesi tamamlandı",
        body="Komisyon işlemi kaydedildi. Yapay zeka çıktısı karar olarak yazılmadı.",
        kind="finalized",
        application_id=application.id,
    )
    append_audit_log(
        db,
        action="commission.finalized",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=user.id,
        details={"ai_disclaimer": AI_DISCLAIMER},
    )
    db.commit()
    db.refresh(application)
    return application
