import time
from collections.abc import Iterator
from typing import Annotated, cast
from uuid import UUID

import anyio.from_thread
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker
from starlette.requests import ClientDisconnect

from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal
from intibak_api.auth.routes import get_db
from intibak_api.authz.rbac import (
    Permission,
    has_permission,
    require_any_permission,
    require_permission,
)
from intibak_api.config import Settings
from intibak_api.documents.queue import JobQueue
from intibak_api.documents.schemas import (
    TERMINAL_STATUSES,
    DocumentOut,
    ExtractionOut,
    UploadUrlRequest,
    UploadUrlResponse,
)
from intibak_api.jobs.runtime import schedule_drain
from intibak_api.limits import assert_queue_capacity
from intibak_api.models.entities import Application, Document, Extraction, User
from intibak_api.storage.base import INCOMING_PREFIX, UploadPresigner

router = APIRouter(tags=["documents"])

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
_QUOTA_EXEMPT_STATUSES = ("rejected",)

CanUpload = Annotated[Principal, Depends(require_permission(Permission.APPLICATION_CREATE))]
CanRead = Annotated[
    Principal,
    Depends(require_any_permission(Permission.APPLICATION_READ_OWN, Permission.APPLICATION_REVIEW)),
]
Db = Annotated[Session, Depends(get_db)]


def _settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def _assert_uploads_open(settings: Settings) -> None:
    if settings.demo_mode:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="demo_uploads_disabled")


def current_user(db: Session, principal: Principal) -> User | None:
    if principal.user_id is not None:
        return db.get(User, principal.user_id)
    return db.scalar(select(User).where(User.auth_subject == principal.subject))


def load_document(db: Session, document_id: UUID, principal: Principal) -> Document:
    """Owner or reviewer only. Anything else is indistinguishable from a missing row."""
    document = db.get(Document, document_id)
    if document is None or document.deleted_at is not None:
        raise _NOT_FOUND
    application = document.application
    if application.deleted_at is not None:
        raise _NOT_FOUND
    if has_permission(principal.role, Permission.APPLICATION_REVIEW):
        return document
    user = current_user(db, principal)
    if user is None or application.user_id != user.id:
        raise _NOT_FOUND
    return document


def _usage(db: Session, user_id: UUID) -> tuple[int, int]:
    row = db.execute(
        select(func.count(Document.id), func.coalesce(func.sum(Document.size_bytes), 0))
        .join(Application, Application.id == Document.application_id)
        .where(Application.user_id == user_id)
        .where(Document.deleted_at.is_(None))
        .where(Document.status.not_in(_QUOTA_EXEMPT_STATUSES))
    ).one()
    return int(row[0]), int(row[1])


@router.post(
    "/applications/{application_id}/documents/upload-url",
    status_code=status.HTTP_201_CREATED,
)
def create_upload_url(
    application_id: UUID,
    body: UploadUrlRequest,
    request: Request,
    principal: CanUpload,
    db: Db,
) -> UploadUrlResponse:
    settings = _settings(request)
    _assert_uploads_open(settings)
    user = current_user(db, principal)
    application = db.get(Application, application_id)
    if (
        user is None
        or application is None
        or application.deleted_at is not None
        or application.user_id != user.id
    ):
        raise _NOT_FOUND
    if application.status != "draft":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="application_not_editable")
    if body.size_bytes > settings.upload_max_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, detail="file_too_large")
    files, used_bytes = _usage(db, user.id)
    if (
        files >= settings.quota_max_files_per_user
        or used_bytes + body.size_bytes > settings.quota_max_bytes_per_user
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="quota_exceeded")
    storage = request.app.state.storage
    if not isinstance(storage, UploadPresigner):
        raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, detail="direct_upload_unavailable")

    document = Document(
        application_id=application.id,
        doc_type=body.doc_type,
        status="pending_upload",
        content_type=body.content_type,
        size_bytes=body.size_bytes,
    )
    db.add(document)
    db.flush()
    document.storage_key = f"{INCOMING_PREFIX}{document.id}"
    upload = storage.presign_upload(
        document.storage_key,
        content_type=body.content_type,
        max_bytes=settings.upload_max_bytes,
        ttl_seconds=settings.upload_url_ttl_seconds,
    )
    append_audit_log(
        db,
        action="document.upload_url_issued",
        resource_type="document",
        resource_id=str(document.id),
        actor_user_id=user.id,
        details={"content_type": body.content_type, "size_bytes": body.size_bytes},
    )
    db.commit()
    return UploadUrlResponse(
        document_id=document.id,
        upload_url=upload.url,
        fields=upload.fields,
        expires_at=upload.expires_at,
        max_bytes=settings.upload_max_bytes,
    )


@router.post("/documents/{document_id}/complete", status_code=status.HTTP_202_ACCEPTED)
def complete_upload(
    document_id: UUID,
    request: Request,
    background: BackgroundTasks,
    principal: CanUpload,
    db: Db,
) -> DocumentOut:
    _assert_uploads_open(_settings(request))
    assert_queue_capacity(request)
    document = load_document(db, document_id, principal)
    if document.status != "pending_upload":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_submitted")
    if not document.storage_key or not request.app.state.storage.exists(document.storage_key):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="upload_missing")
    document.status = "queued"
    document.progress = 5
    append_audit_log(
        db,
        action="document.queued",
        resource_type="document",
        resource_id=str(document.id),
        actor_user_id=document.application.user_id,
    )
    db.commit()
    queue = cast(JobQueue, request.app.state.job_queue)
    try:
        anyio.from_thread.run(queue.enqueue_document, document.id)
    except Exception:
        # Document row stays queued so a later recovery pass can retry.
        pass
    background.add_task(schedule_drain, request.app)
    return DocumentOut.of(document)


@router.post("/documents/{document_id}/local-upload", status_code=status.HTTP_204_NO_CONTENT)
async def local_upload(
    document_id: UUID,
    request: Request,
    principal: CanUpload,
    db: Db,
) -> None:
    """Development-only raw upload when STORAGE_BACKEND=local. Objects are never served back."""
    settings = _settings(request)
    _assert_uploads_open(settings)
    if settings.storage_backend != "local" or settings.app_env == "production":
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Not found")
    document = load_document(db, document_id, principal)
    if document.status != "pending_upload" or not document.storage_key:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_submitted")
    buffer = bytearray()
    try:
        async for chunk in request.stream():
            buffer.extend(chunk)
            if len(buffer) > settings.upload_max_bytes:
                raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, detail="file_too_large")
    except ClientDisconnect as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="upload_interrupted") from exc
    data = bytes(buffer)
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="empty_upload")
    content_type = request.headers.get("content-type", "").split(";")[0].strip()
    if document.content_type and content_type and content_type != document.content_type:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="content_type_mismatch")
    request.app.state.storage.put(
        document.storage_key, data, content_type or "application/octet-stream"
    )
    append_audit_log(
        db,
        action="document.local_uploaded",
        resource_type="document",
        resource_id=str(document.id),
        actor_user_id=document.application.user_id,
        details={"size_bytes": len(data)},
    )
    db.commit()


@router.get("/documents/{document_id}")
def get_document(document_id: UUID, principal: CanRead, db: Db) -> DocumentOut:
    return DocumentOut.of(load_document(db, document_id, principal))


@router.get("/documents/{document_id}/extraction")
def get_extraction(document_id: UUID, principal: CanRead, db: Db) -> ExtractionOut:
    document = load_document(db, document_id, principal)
    extraction = db.scalar(
        select(Extraction)
        .where(Extraction.document_id == document.id)
        .where(Extraction.deleted_at.is_(None))
        .order_by(Extraction.created_at.desc())
        .limit(1)
    )
    if extraction is None:
        raise _NOT_FOUND
    return ExtractionOut(
        document_id=document.id,
        extractor_version=extraction.extractor_version,
        confidence=float(extraction.confidence) if extraction.confidence is not None else None,
        needs_review=extraction.needs_review,
        created_at=extraction.created_at,
        payload=extraction.payload,
    )


def _sse(event: str, data: str) -> str:
    return f"event: {event}\ndata: {data}\n\n"


def _progress_stream(
    factory: sessionmaker[Session], document_id: UUID, settings: Settings
) -> Iterator[str]:
    deadline = time.monotonic() + settings.sse_max_duration_seconds
    last_sent = ""
    yield f"retry: {int(settings.sse_poll_interval_seconds * 1000) * 3}\n\n"
    while True:
        with factory() as db:
            document = db.get(Document, document_id)
            snapshot = DocumentOut.of(document) if document else None
        if snapshot is None:
            yield _sse("error", '{"detail":"not_found"}')
            return
        data = snapshot.model_dump_json()
        if data != last_sent:
            yield _sse("progress", data)
            last_sent = data
        if snapshot.status in TERMINAL_STATUSES:
            yield _sse("done", data)
            return
        if time.monotonic() >= deadline:
            yield _sse("timeout", '{"detail":"reconnect"}')
            return
        time.sleep(settings.sse_poll_interval_seconds)


@router.get("/documents/{document_id}/events")
def document_events(
    document_id: UUID, request: Request, principal: CanRead, db: Db
) -> StreamingResponse:
    document = load_document(db, document_id, principal)
    factory = cast(sessionmaker[Session], request.app.state.session_factory)
    return StreamingResponse(
        _progress_stream(factory, document.id, _settings(request)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
