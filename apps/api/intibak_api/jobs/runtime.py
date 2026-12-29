"""Queue recovery and in-process drain. Applications stay in the database if Redis is down."""

from __future__ import annotations

import logging
from typing import cast
from uuid import UUID

from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.config import Settings
from intibak_api.documents.pipeline import PipelineDeps, process_document
from intibak_api.documents.queue import (
    PROCESS_DOCUMENT,
    PROCESS_RAG_INDEX,
    PROCESS_RECOMMEND,
    PROCESS_REPORT,
    JobQueue,
    MemoryJobQueue,
)
from intibak_api.models.entities import Application, Document

logger = logging.getLogger("intibak_api.jobs")

QUEUED_DOCUMENT = frozenset({"queued"})
QUEUED_APPLICATION = frozenset({"queued", "processing"})


def queue_depth_sync(app: FastAPI) -> int:
    factory = cast(sessionmaker[Session], app.state.session_factory)
    with factory() as db:
        docs = db.scalars(select(Document.id).where(Document.status == "queued")).all()
        apps = db.scalars(
            select(Application.id).where(Application.status.in_(tuple(QUEUED_APPLICATION)))
        ).all()
    memory = getattr(app.state, "memory_jobs", None)
    extra = len(memory.pending) if isinstance(memory, MemoryJobQueue) else 0
    return len(docs) + len(apps) + extra


async def recover_queued_jobs(app: FastAPI) -> int:
    queue = cast(JobQueue, app.state.job_queue)
    factory = cast(sessionmaker[Session], app.state.session_factory)
    recovered = 0
    with factory() as db:
        documents = db.scalars(select(Document).where(Document.status == "queued")).all()
        applications = db.scalars(
            select(Application).where(Application.status.in_(tuple(QUEUED_APPLICATION)))
        ).all()
    for document in documents:
        try:
            await queue.enqueue_document(document.id)
            recovered += 1
        except Exception:
            logger.warning("recover_document_failed document_id=%s", document.id)
    for application in applications:
        try:
            await queue.enqueue_recommend(application.id)
            recovered += 1
        except Exception:
            logger.warning("recover_application_failed application_id=%s", application.id)
    return recovered


def drain_memory_jobs(app: FastAPI) -> int:
    memory = getattr(app.state, "memory_jobs", None)
    if not isinstance(memory, MemoryJobQueue):
        return 0
    settings = cast(Settings, app.state.settings)
    factory = cast(sessionmaker[Session], app.state.session_factory)
    processed = 0
    while True:
        item = memory.pop()
        if item is None:
            break
        kind, resource_id = item
        try:
            _run_one(app, settings, factory, kind, resource_id)
            processed += 1
        except Exception:
            logger.exception("memory_job_failed kind=%s id=%s", kind, resource_id)
    return processed


def _run_one(
    app: FastAPI,
    settings: Settings,
    factory: sessionmaker[Session],
    kind: str,
    resource_id: str,
) -> None:
    if kind == PROCESS_RECOMMEND:
        from intibak_api.applications.jobs import process_recommendation

        process_recommendation(settings, factory, UUID(resource_id))
        return
    if kind == PROCESS_REPORT:
        from intibak_api.reports.jobs import process_report

        process_report(settings, factory, app.state.storage, UUID(resource_id))
        return
    if kind == PROCESS_RAG_INDEX:
        from intibak_api.rag.jobs import process_rag_index

        process_rag_index(settings, factory)
        return
    if kind == PROCESS_DOCUMENT:
        deps = getattr(app.state, "pipeline_deps", None)
        if isinstance(deps, PipelineDeps):
            process_document(deps, UUID(resource_id))
            return
        logger.info("document_job_waiting_for_worker document_id=%s", resource_id)


def schedule_drain(app: FastAPI) -> None:
    settings = cast(Settings, app.state.settings)
    if settings.app_env == "development" or settings.job_backend == "memory":
        drain_memory_jobs(app)


def start_drain_thread(app: FastAPI) -> None:
    settings = cast(Settings, app.state.settings)
    if not (settings.app_env == "development" or settings.job_backend == "memory"):
        return
    if getattr(app.state, "drain_thread_started", False):
        return
    app.state.drain_thread_started = True

    def _loop() -> None:
        import time

        while True:
            try:
                drain_memory_jobs(app)
            except Exception:
                logger.exception("drain_thread_failed")
            time.sleep(0.05)

    import threading

    thread = threading.Thread(target=_loop, name="intibak-drain", daemon=True)
    thread.start()
