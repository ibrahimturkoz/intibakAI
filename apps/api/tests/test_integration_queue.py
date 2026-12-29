"""Integration: API + database + Arq queue and worker over a Redis-compatible backend."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import fakeredis
import httpx
import pytest
from arq.connections import ArqRedis
from arq.worker import Worker
from fastapi import FastAPI
from intibak_api.applications import jobs
from intibak_api.applications.jobs import process_recommendation
from intibak_api.documents.pipeline import PipelineDeps
from intibak_api.documents.queue import ArqJobQueue, MemoryJobQueue, ResilientJobQueue
from intibak_api.documents.worker import WorkerSettings
from intibak_api.jobs.runtime import drain_memory_jobs, queue_depth_sync, recover_queued_jobs
from intibak_api.models.entities import Application, Decision, Match

from auth_helpers import bearer_for, client_for, create_user
from doc_helpers import MemoryStorage, make_doc_app, make_pdf, session_of
from test_document_pipeline import FakeExtractor, FakeScanner


def _arq_pool() -> ArqRedis:
    server = fakeredis.FakeAsyncRedis()
    return ArqRedis(connection_pool=server.connection_pool)


def _deps(app: FastAPI, storage: MemoryStorage) -> PipelineDeps:
    return PipelineDeps(
        settings=app.state.settings,
        session_factory=app.state.session_factory,
        storage=storage,
        scanner=FakeScanner(),
        extractor=FakeExtractor(),
    )


async def _drain(pool: ArqRedis, deps: PipelineDeps) -> Worker:
    worker = Worker(
        functions=WorkerSettings.functions,
        redis_pool=pool,
        burst=True,
        poll_delay=0.01,
        handle_signals=False,
        keep_result=WorkerSettings.keep_result,
        ctx={"deps": deps},
    )
    await worker.main()
    return worker


def _staging_app(tmp_path: Path) -> tuple[FastAPI, MemoryStorage]:
    return make_doc_app(
        tmp_path,
        app_env="staging",
        job_backend="arq",
        report_signing_key="integration-report-key",
        api_rate_limit_per_ip=1000,
    )


def test_api_db_and_arq_worker_round_trip(tmp_path: Path) -> None:
    app, storage = _staging_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    chair = bearer_for(app, create_user(app, "c@bartin.edu.tr", "commission_chair"))
    deps = _deps(app, storage)
    pdf = make_pdf(["MAT101 Matematik I 3 0 6 AA"])

    async def scenario() -> None:
        pool = _arq_pool()
        queue = ArqJobQueue("redis://localhost:6379/0")
        queue._pool = pool
        app.state.job_queue = ResilientJobQueue(queue)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as api:
            created = await api.post(
                "/applications", json={"application_type": "muafiyet"}, headers=student
            )
            assert created.status_code == 201
            app_id = created.json()["id"]

            issued = await api.post(
                f"/applications/{app_id}/documents/upload-url",
                json={"content_type": "application/pdf", "size_bytes": len(pdf)},
                headers=student,
            )
            doc_id = issued.json()["document_id"]
            storage.put(f"incoming/{doc_id}", pdf)
            done = await api.post(f"/documents/{doc_id}/complete", headers=student)
            assert done.status_code == 202

            submitted = await api.post(f"/applications/{app_id}/submit", json={}, headers=student)
            assert submitted.status_code == 202
            await queue.enqueue_recommend(UUID(app_id))  # duplicate is a no-op
            assert await queue.depth() == 2
            assert queue_depth_sync(app) == 2

            waiting = (await api.get(f"/applications/{app_id}", headers=student)).json()
            assert waiting["status"] == "queued"
            assert waiting["recommendation"] is None

            worker = await _drain(pool, deps)
            assert worker.jobs_complete == 2
            assert await queue.depth() == 0

            document = (await api.get(f"/documents/{doc_id}", headers=student)).json()
            assert document["status"] == "processed"
            extraction = await api.get(f"/documents/{doc_id}/extraction", headers=student)
            assert extraction.status_code == 200

            detail = (await api.get(f"/applications/{app_id}", headers=student)).json()
            assert detail["status"] == "awaiting_commission"
            item = detail["recommendation"]["items"][0]

            decided = await api.post(
                f"/commission/applications/{app_id}/decisions",
                json={
                    "target_code": item["target_code"],
                    "source_codes": item["source_codes"],
                    "outcome": "onay",
                    "rationale": "Komisyon icerik uyumunu uygun buldu.",
                },
                headers=chair,
            )
            assert decided.status_code == 200
            final = await api.post(f"/commission/applications/{app_id}/finalize", headers=chair)
            assert final.status_code == 200

            report = await api.post(f"/commission/applications/{app_id}/reports", headers=chair)
            assert report.status_code == 200
            assert report.json()["status"] == "pending"
            await _drain(pool, deps)
            ready = await api.get(f"/reports/{report.json()['id']}", headers=chair)
            assert ready.json()["status"] == "ready"
            body = await api.get(f"/reports/{report.json()['id']}/pdf", headers=student)
            assert body.content.startswith(b"%PDF")

        with session_of(app) as db:
            stored = db.get(Application, UUID(app_id))
            assert stored is not None and stored.status == "decided"
            assert db.query(Match).filter(Match.application_id == stored.id).count() == 1
            assert db.query(Decision).filter(Decision.application_id == stored.id).count() == 1
        await pool.aclose()

    asyncio.run(scenario())


def test_resubmission_after_undo_is_processed_by_arq(tmp_path: Path) -> None:
    app, storage = _staging_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    deps = _deps(app, storage)

    async def scenario() -> None:
        pool = _arq_pool()
        queue = ArqJobQueue("redis://localhost:6379/0")
        queue._pool = pool
        app.state.job_queue = queue
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as api:
            created = await api.post("/applications", json={}, headers=student)
            app_id = created.json()["id"]
            await api.post(f"/applications/{app_id}/submit", json={}, headers=student)
            await _drain(pool, deps)
            undone = await api.post(f"/applications/{app_id}/undo", headers=student)
            assert undone.json()["status"] == "draft"
            await api.post(f"/applications/{app_id}/submit", json={}, headers=student)
            await _drain(pool, deps)
            detail = (await api.get(f"/applications/{app_id}", headers=student)).json()
            assert detail["status"] == "awaiting_commission"
        await pool.aclose()

    asyncio.run(scenario())


def test_recovery_requeues_rows_left_behind_by_an_outage(tmp_path: Path) -> None:
    app, storage = make_doc_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    client = client_for(app)

    class DownQueue:
        def __getattr__(self, name: str) -> Any:
            async def fail(*_args: object) -> None:
                raise ConnectionError(name)

            return fail

    app.state.job_queue = ResilientJobQueue(DownQueue())
    app_id = client.post("/applications", json={}, headers=student).json()["id"]
    pdf = make_pdf(["MAT101 Matematik I 3 0 6 AA"])
    doc_id = client.post(
        f"/applications/{app_id}/documents/upload-url",
        json={"content_type": "application/pdf", "size_bytes": len(pdf)},
        headers=student,
    ).json()["document_id"]
    storage.put(f"incoming/{doc_id}", pdf)
    assert client.post(f"/documents/{doc_id}/complete", headers=student).status_code == 202
    assert (
        client.post(f"/applications/{app_id}/submit", json={}, headers=student).status_code == 202
    )
    assert client.get(f"/applications/{app_id}", headers=student).json()["status"] == "queued"
    assert app.state.job_queue.last_enqueue_ok is False
    assert asyncio.run(app.state.job_queue.depth()) == 0

    app.state.job_queue = app.state.memory_jobs
    app.state.pipeline_deps = _deps(app, storage)
    assert asyncio.run(recover_queued_jobs(app)) == 2
    assert drain_memory_jobs(app) == 2
    assert client.get(f"/documents/{doc_id}", headers=student).json()["status"] == "processed"
    detail = client.get(f"/applications/{app_id}", headers=student).json()
    assert detail["status"] == "awaiting_commission"


def test_resilient_queue_falls_back_to_memory() -> None:
    class DownQueue:
        def __getattr__(self, name: str) -> Any:
            async def fail(*_args: object) -> None:
                raise ConnectionError(name)

            return fail

    async def scenario() -> None:
        memory = MemoryJobQueue()
        queue = ResilientJobQueue(DownQueue(), memory)
        resource = uuid4()
        await queue.enqueue_document(resource)
        await queue.enqueue_report(resource)
        await queue.enqueue_recommend(resource)
        await queue.enqueue_rag_index()
        assert await queue.depth() == 4
        healthy = ResilientJobQueue(MemoryJobQueue())
        await healthy.enqueue_rag_index()
        assert healthy.last_enqueue_ok is True
        assert await healthy.depth() == 1

    asyncio.run(scenario())


def test_recommendation_job_is_idempotent_and_respects_undo(tmp_path: Path) -> None:
    app, _ = make_doc_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    client = client_for(app)
    settings, factory = app.state.settings, app.state.session_factory
    app_id = client.post("/applications", json={}, headers=student).json()["id"]
    assert process_recommendation(settings, factory, uuid4()) == "missing"
    assert process_recommendation(settings, factory, UUID(app_id)) == "cancelled"
    client.post(f"/applications/{app_id}/submit", json={}, headers=student)
    assert process_recommendation(settings, factory, UUID(app_id)) == "ready"
    with session_of(app) as db:
        assert db.query(Match).count() == 1


def test_failed_recommendation_falls_back_and_is_never_dropped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, _ = make_doc_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    client = client_for(app)
    settings, factory = app.state.settings, app.state.session_factory
    app_id = UUID(client.post("/applications", json={}, headers=student).json()["id"])
    client.post(f"/applications/{app_id}/submit", json={}, headers=student)
    with session_of(app) as db:
        db.get(Application, app_id).status = "queued"
        db.commit()

    original = jobs.finish_recommendation
    failures = [RuntimeError("down"), RuntimeError("down")]

    def flaky(*args: Any, **kwargs: Any) -> Any:
        if failures:
            raise failures.pop()
        return original(*args, **kwargs)

    monkeypatch.setattr(jobs, "finish_recommendation", flaky)
    assert process_recommendation(settings, factory, app_id) == "queued"
    failures.append(RuntimeError("down"))
    assert process_recommendation(settings, factory, app_id) == "ready_mock"
    with session_of(app) as db:
        assert db.query(Decision).count() == 0
