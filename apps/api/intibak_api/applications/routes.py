import time
from collections.abc import Iterator
from typing import Annotated, Any, cast
from uuid import UUID

import anyio.from_thread
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.applications.schemas import (
    ApplicationCreate,
    ApplicationDetail,
    ApplicationSummary,
    DraftPatch,
    SubmitAccepted,
    SubmitRequest,
    SyntheticAttach,
)
from intibak_api.applications.service import (
    PENDING_REVIEW,
    assert_can_read,
    create_application,
    detail_of,
    load_application,
    patch_draft,
    resolve_user,
    submit_application,
    summary_of,
    undo_submit,
)
from intibak_api.applications.synthetic import SYNTHETIC_NOTE, list_synthetic_cases
from intibak_api.auth.base import Principal
from intibak_api.auth.routes import get_db
from intibak_api.authz.rbac import Permission, require_any_permission, require_permission
from intibak_api.config import Settings
from intibak_api.documents.queue import JobQueue, recommend_job_id
from intibak_api.documents.schemas import DocumentOut
from intibak_api.jobs.runtime import schedule_drain
from intibak_api.limits import assert_queue_capacity
from intibak_api.models.entities import Application

router = APIRouter(tags=["applications"])

CanCreate = Annotated[Principal, Depends(require_permission(Permission.APPLICATION_CREATE))]
CanRead = Annotated[
    Principal,
    Depends(require_any_permission(Permission.APPLICATION_READ_OWN, Permission.APPLICATION_REVIEW)),
]
Db = Annotated[Session, Depends(get_db)]


def _settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


@router.get("/synthetic/cases")
def synthetic_cases(request: Request, principal: CanCreate) -> dict[str, Any]:
    _ = principal
    return {
        "note": SYNTHETIC_NOTE,
        "cases": list_synthetic_cases(),
        "uploads_enabled": not _settings(request).demo_mode,
    }


@router.post("/applications", status_code=status.HTTP_201_CREATED)
def create_draft(body: ApplicationCreate, principal: CanCreate, db: Db) -> ApplicationDetail:
    application = create_application(db, principal, body.application_type)
    return detail_of(load_application(db, application.id))


@router.get("/applications")
def list_own(principal: CanCreate, db: Db) -> list[ApplicationSummary]:
    user = resolve_user(db, principal)
    rows = db.scalars(
        select(Application)
        .where(Application.user_id == user.id)
        .where(Application.deleted_at.is_(None))
        .order_by(Application.created_at.desc())
    ).all()
    return [summary_of(row) for row in rows]


@router.get("/applications/{application_id}")
def get_application(application_id: UUID, principal: CanRead, db: Db) -> ApplicationDetail:
    application = load_application(db, application_id)
    assert_can_read(db, principal, application)
    return detail_of(application)


@router.patch("/applications/{application_id}")
def save_draft(
    application_id: UUID, body: DraftPatch, request: Request, principal: CanCreate, db: Db
) -> ApplicationDetail:
    application = load_application(db, application_id)
    patch_draft(db, principal, application, body, demo_mode=_settings(request).demo_mode)
    return detail_of(load_application(db, application_id))


@router.post("/applications/{application_id}/synthetic-case")
def attach_synthetic(
    application_id: UUID, body: SyntheticAttach, principal: CanCreate, db: Db
) -> ApplicationDetail:
    application = load_application(db, application_id)
    patch_draft(db, principal, application, DraftPatch(synthetic_case_id=body.case_id))
    return detail_of(load_application(db, application_id))


@router.post("/applications/{application_id}/submit", status_code=status.HTTP_202_ACCEPTED)
def submit(
    application_id: UUID,
    body: SubmitRequest,
    request: Request,
    background: BackgroundTasks,
    principal: CanCreate,
    db: Db,
) -> SubmitAccepted:
    assert_queue_capacity(request)
    application = load_application(db, application_id)
    submit_application(db, principal, application, _settings(request), body.idempotency_key)
    queue = cast(JobQueue, request.app.state.job_queue)
    try:
        anyio.from_thread.run(queue.enqueue_recommend, application.id)
    except Exception:
        # Row stays queued; recovery re-enqueues when Redis returns.
        pass
    background.add_task(schedule_drain, request.app)
    return SubmitAccepted(
        job_id=recommend_job_id(application.id),
        application_id=application.id,
        status="queued",
    )


def _sse(event: str, data: str) -> str:
    return f"event: {event}\ndata: {data}\n\n"


def _application_stream(
    factory: sessionmaker[Session], application_id: UUID, settings: Settings
) -> Iterator[str]:
    deadline = time.monotonic() + settings.sse_max_duration_seconds
    last_sent = ""
    yield f"retry: {int(settings.sse_poll_interval_seconds * 1000) * 3}\n\n"
    terminal = {"awaiting_commission", "in_review", "decided", "withdrawn", "draft"}
    while True:
        with factory() as session:
            application = session.get(Application, application_id)
            snapshot = detail_of(application) if application else None
        if snapshot is None:
            yield _sse("error", '{"detail":"not_found"}')
            return
        data = snapshot.model_dump_json()
        if data != last_sent:
            yield _sse("progress", data)
            last_sent = data
        if snapshot.status in terminal and snapshot.status not in {"queued", "processing"}:
            yield _sse("done", data)
            return
        if time.monotonic() >= deadline:
            yield _sse("timeout", '{"detail":"reconnect"}')
            return
        time.sleep(settings.sse_poll_interval_seconds)


@router.get("/applications/{application_id}/events")
def application_events(
    application_id: UUID, request: Request, principal: CanRead, db: Db
) -> StreamingResponse:
    application = load_application(db, application_id)
    assert_can_read(db, principal, application)
    factory = cast(sessionmaker[Session], request.app.state.session_factory)
    return StreamingResponse(
        _application_stream(factory, application.id, _settings(request)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/applications/{application_id}/undo")
def undo(application_id: UUID, principal: CanCreate, db: Db) -> ApplicationDetail:
    application = load_application(db, application_id)
    undo_submit(db, principal, application)
    return detail_of(load_application(db, application_id))


@router.get("/applications/{application_id}/documents")
def list_documents(application_id: UUID, principal: CanRead, db: Db) -> list[DocumentOut]:
    application = load_application(db, application_id)
    assert_can_read(db, principal, application)
    return [
        DocumentOut.of(document)
        for document in application.documents
        if document.deleted_at is None
    ]


@router.get("/commission/applications")
def list_pending(
    principal: Annotated[Principal, Depends(require_permission(Permission.APPLICATION_REVIEW))],
    db: Db,
) -> list[ApplicationSummary]:
    rows = db.scalars(
        select(Application)
        .where(Application.deleted_at.is_(None))
        .where(Application.status.in_(tuple(PENDING_REVIEW | {"decided"})))
        .order_by(Application.submitted_at.desc())
    ).all()
    return [summary_of(row) for row in rows]


@router.get("/commission/applications/{application_id}")
def commission_detail(
    application_id: UUID,
    principal: Annotated[Principal, Depends(require_permission(Permission.APPLICATION_REVIEW))],
    db: Db,
) -> ApplicationDetail:
    application = load_application(db, application_id)
    if application.status == "draft":
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    _ = principal
    return detail_of(application)
