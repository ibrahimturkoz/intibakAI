from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from intibak_api.applications.schemas import (
    ApplicationDetail,
    DecisionOut,
    DecisionWrite,
    ExceptionWrite,
)
from intibak_api.applications.service import (
    finalize_application,
    load_application,
    record_decision,
    record_exception,
    undo_decision,
)
from intibak_api.auth.base import Principal
from intibak_api.auth.routes import get_db
from intibak_api.authz.rbac import Permission, require_permission
from intibak_api.config import Settings

router = APIRouter(tags=["commission"])

CanReview = Annotated[Principal, Depends(require_permission(Permission.APPLICATION_REVIEW))]
CanApprove = Annotated[Principal, Depends(require_permission(Permission.DECISION_APPROVE))]
Db = Annotated[Session, Depends(get_db)]


@router.post("/commission/applications/{application_id}/decisions")
def write_decision(
    application_id: UUID, body: DecisionWrite, principal: CanReview, db: Db
) -> DecisionOut:
    application = load_application(db, application_id)
    row = record_decision(db, principal, application, body)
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


@router.post("/commission/applications/{application_id}/exceptions")
def write_exception(
    application_id: UUID, body: ExceptionWrite, principal: CanReview, db: Db
) -> DecisionOut:
    application = load_application(db, application_id)
    row = record_exception(db, principal, application, body)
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


@router.post("/commission/applications/{application_id}/undo")
def undo_last(application_id: UUID, principal: CanReview, db: Db) -> ApplicationDetail:
    application = load_application(db, application_id)
    undo_decision(db, principal, application)
    from intibak_api.applications.service import detail_of

    return detail_of(load_application(db, application_id))


@router.post("/commission/applications/{application_id}/finalize")
def finalize(
    application_id: UUID, principal: CanApprove, db: Db, request: Request
) -> ApplicationDetail:
    application = load_application(db, application_id)
    settings = cast(Settings, request.app.state.settings)
    finalize_application(db, principal, application, retention_days=settings.retention_days)
    from intibak_api.applications.service import detail_of

    return detail_of(load_application(db, application_id))
