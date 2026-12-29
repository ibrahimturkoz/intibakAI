import asyncio
import json
import os
import socket
import struct
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast
from uuid import UUID

import fakeredis
import pytest
from arq import Retry
from intibak_api.config import Settings
from intibak_api.documents.antivirus import (
    ClamdScanner,
    ScannerUnavailableError,
    ScanResult,
    parse_clamd_reply,
)
from intibak_api.documents.extraction import ExtractionOutcome, ProgressCallback
from intibak_api.documents.files import SanitizedFile
from intibak_api.documents.pipeline import PipelineDeps, process_document
from intibak_api.documents.queue import DEAD_LETTER_KEY
from intibak_api.documents.worker import process_document_job
from intibak_api.models.entities import AuditLog, Document, Extraction
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from auth_helpers import bearer_for, client_for, create_user
from doc_helpers import create_application, make_doc_app, make_pdf, session_of

# Assembled at runtime so desktop antivirus does not quarantine this test file.
EICAR = ("X5O!P%@AP[4\\PZX54(P^)7CC)7}$" + "EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*").encode()
TRANSCRIPT = make_pdf(["MAT101 Matematik I 3 0 6 AA"])


class FakeScanner:
    def __init__(self, *, available: bool = True) -> None:
        self.available = available
        self.calls = 0

    def scan(self, data: bytes) -> ScanResult:
        self.calls += 1
        if not self.available:
            raise ScannerUnavailableError("down")
        if EICAR in data:
            return ScanResult(clean=False, signature="Eicar-Test-Signature")
        return ScanResult(clean=True)


class FakeExtractor:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls = 0

    def extract(self, file: SanitizedFile, report: ProgressCallback) -> ExtractionOutcome:
        self.calls += 1
        if self.fail:
            raise RuntimeError("ocr crashed")
        report(70)
        return ExtractionOutcome(
            text="MAT101 Matematik I",
            readability=0.92,
            payload={"source": "heuristic", "courses": [{"course_code": "MAT101"}]},
            confidence=0.8,
            needs_review=False,
        )


class Env:
    def __init__(self, tmp_path: Path) -> None:
        self.app, self.storage = make_doc_app(tmp_path)
        self.student = create_user(self.app, "s@ogr.bartin.edu.tr", "student")
        self.application = create_application(self.app, self.student)
        self.scanner = FakeScanner()
        self.extractor = FakeExtractor()

    def deps(self) -> PipelineDeps:
        return PipelineDeps(
            settings=cast(Settings, self.app.state.settings),
            session_factory=cast(sessionmaker[Session], self.app.state.session_factory),
            storage=self.storage,
            scanner=self.scanner,
            extractor=self.extractor,
        )

    def upload(self, data: bytes, content_type: str = "application/pdf", **kw: Any) -> UUID:
        application = kw.get("application", self.application)
        with session_of(self.app) as db:
            document = Document(
                application_id=application, content_type=content_type, status="queued"
            )
            db.add(document)
            db.flush()
            document.storage_key = f"incoming/{document.id}"
            db.commit()
            self.storage.put(document.storage_key, data)
            return document.id

    def document(self, document_id: UUID) -> Document:
        with session_of(self.app) as db:
            document = db.get(Document, document_id)
            assert document is not None
            return document


@pytest.fixture
def env(tmp_path: Path) -> Env:
    return Env(tmp_path)


def test_clean_pdf_is_sanitized_extracted_and_stored(env: Env) -> None:
    document_id = env.upload(TRANSCRIPT)
    assert process_document(env.deps(), document_id) == "processed"
    document = env.document(document_id)
    assert (document.status, document.scan_status, document.progress) == ("processed", "clean", 100)
    assert document.storage_key == f"clean/{document_id}"
    assert set(env.storage.objects) == {f"clean/{document_id}"}
    assert float(document.readability_score or 0) == pytest.approx(0.92)
    assert document.content_sha256 and len(document.content_sha256) == 64
    with session_of(env.app) as db:
        extraction = db.scalar(select(Extraction).where(Extraction.document_id == document_id))
        assert extraction is not None and extraction.payload["courses"][0]["course_code"]


def test_eicar_inside_pdf_is_quarantined_and_never_processed(env: Env) -> None:
    document_id = env.upload(TRANSCRIPT + b"\n%" + EICAR)
    assert process_document(env.deps(), document_id) == "quarantined"
    document = env.document(document_id)
    assert (document.status, document.scan_status) == ("quarantined", "quarantined")
    assert document.error_code == "malware_detected"
    assert set(env.storage.objects) == {f"quarantine/{document_id}"}
    assert env.extractor.calls == 0
    with session_of(env.app) as db:
        audit = db.scalar(select(AuditLog).where(AuditLog.action == "document.quarantined"))
        assert audit is not None and audit.details["signature"] == "Eicar-Test-Signature"


def test_bare_eicar_file_is_rejected_before_scanning(env: Env) -> None:
    document_id = env.upload(EICAR)
    assert process_document(env.deps(), document_id) == "rejected"
    assert env.document(document_id).error_code == "unsupported_type"
    assert env.storage.objects == {}


@pytest.mark.parametrize(
    ("data", "content_type", "code"),
    [
        (b"%PDF-1.7\n" + bytes(range(256)) * 20, "application/pdf", "corrupt_file"),
        (TRANSCRIPT, "image/png", "type_mismatch"),
        (b"", "application/pdf", "empty_file"),
    ],
)
def test_bad_files_are_rejected_and_deleted(
    env: Env, data: bytes, content_type: str, code: str
) -> None:
    document_id = env.upload(data, content_type)
    assert process_document(env.deps(), document_id) == "rejected"
    document = env.document(document_id)
    assert (document.status, document.error_code) == ("rejected", code)
    assert env.storage.objects == {}
    assert env.extractor.calls == 0


def test_scanner_outage_fails_closed(env: Env) -> None:
    env.scanner.available = False
    document_id = env.upload(TRANSCRIPT)
    with pytest.raises(ScannerUnavailableError):
        process_document(env.deps(), document_id)
    document = env.document(document_id)
    assert document.status == "scanning"
    assert document.scan_status == "pending"
    assert env.extractor.calls == 0


def test_reprocessing_and_duplicate_hash_skip_extraction(env: Env) -> None:
    first = env.upload(TRANSCRIPT)
    process_document(env.deps(), first)
    assert process_document(env.deps(), first) == "processed"
    second = env.upload(TRANSCRIPT)
    assert process_document(env.deps(), second) == "processed"
    assert env.extractor.calls == 1
    with session_of(env.app) as db:
        reused = db.scalar(select(Extraction).where(Extraction.document_id == second))
        assert reused is not None and reused.payload["reused_from"] == str(first)

    other = create_user(env.app, "o@ogr.bartin.edu.tr", "student")
    third = env.upload(TRANSCRIPT, application=create_application(env.app, other))
    process_document(env.deps(), third)
    assert env.extractor.calls == 2


def _ctx(env: Env, redis: Any, job_try: int) -> dict[str, Any]:
    return {"deps": env.deps(), "redis": redis, "job_try": job_try}


def test_worker_retries_then_dead_letters(env: Env) -> None:
    env.extractor.fail = True
    document_id = env.upload(TRANSCRIPT)
    redis = fakeredis.FakeAsyncRedis()
    with pytest.raises(Retry):
        asyncio.run(process_document_job(_ctx(env, redis, 1), str(document_id)))
    assert env.document(document_id).status == "processing"

    result = asyncio.run(process_document_job(_ctx(env, redis, 3), str(document_id)))
    assert result == "failed"
    document = env.document(document_id)
    assert (document.status, document.error_code) == ("failed", "processing_failed")
    entries = asyncio.run(redis.lrange(DEAD_LETTER_KEY, 0, -1))
    entry = json.loads(entries[0])
    assert entry == {**entry, "document_id": str(document_id), "error": "RuntimeError", "tries": 3}


class RecordingQueue:
    def __init__(self) -> None:
        self.enqueued: list[UUID] = []

    async def enqueue_document(self, document_id: UUID) -> None:
        self.enqueued.append(document_id)

    async def enqueue_report(self, report_id: UUID) -> None:
        self.enqueued.append(report_id)


def test_complete_requires_uploaded_object_and_enqueues_once(tmp_path: Path) -> None:
    app, storage = make_doc_app(tmp_path)
    queue = RecordingQueue()
    app.state.job_queue = queue
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    application_id = create_application(app, student)
    client, headers = client_for(app), bearer_for(app, student)
    document_id = client.post(
        f"/applications/{application_id}/documents/upload-url",
        json={"content_type": "application/pdf", "size_bytes": len(TRANSCRIPT)},
        headers=headers,
    ).json()["document_id"]

    missing = client.post(f"/documents/{document_id}/complete", headers=headers)
    assert missing.json()["detail"] == "upload_missing"
    storage.put(f"incoming/{document_id}", TRANSCRIPT)
    done = client.post(f"/documents/{document_id}/complete", headers=headers)
    assert done.status_code == 202
    assert done.json()["status"] == "queued"
    again = client.post(f"/documents/{document_id}/complete", headers=headers)
    assert again.status_code == 409
    assert queue.enqueued == [UUID(document_id)]


@pytest.fixture
def fake_clamd() -> Iterator[tuple[str, int]]:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen()

    def serve() -> None:
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                return
            with conn:
                command = b""
                while not command.endswith(b"\0"):
                    command += conn.recv(1)
                if command == b"zPING\0":
                    conn.sendall(b"PONG\0")
                    continue
                payload = b""
                while True:
                    size = struct.unpack("!L", conn.recv(4, socket.MSG_WAITALL))[0]
                    if size == 0:
                        break
                    payload += conn.recv(size, socket.MSG_WAITALL)
                verdict = (
                    b"stream: Eicar-Signature FOUND\0" if EICAR in payload else b"stream: OK\0"
                )
                conn.sendall(verdict)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    yield server.getsockname()
    server.close()


def test_clamd_client_speaks_instream(fake_clamd: tuple[str, int]) -> None:
    scanner = ClamdScanner(*fake_clamd, timeout=5)
    assert scanner.ping() is True
    assert scanner.scan(TRANSCRIPT * 50) == ScanResult(clean=True)
    infected = scanner.scan(TRANSCRIPT + EICAR)
    assert infected == ScanResult(clean=False, signature="Eicar-Signature")


def test_clamd_errors_and_outages_fail_closed() -> None:
    with pytest.raises(ScannerUnavailableError):
        parse_clamd_reply("INSTREAM size limit exceeded. ERROR")
    with pytest.raises(ScannerUnavailableError):
        ClamdScanner("127.0.0.1", 1, timeout=1).scan(b"x")


@pytest.mark.skipif(not os.environ.get("CLAMAV_TEST_HOST"), reason="set CLAMAV_TEST_HOST")
def test_real_clamd_detects_eicar() -> None:
    scanner = ClamdScanner(os.environ["CLAMAV_TEST_HOST"], 3310, timeout=30)
    assert scanner.scan(EICAR).clean is False
    assert scanner.scan(TRANSCRIPT).clean is True
