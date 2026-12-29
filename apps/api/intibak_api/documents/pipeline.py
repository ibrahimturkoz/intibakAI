import hashlib
import logging
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.audit import append_audit_log
from intibak_api.config import Settings
from intibak_api.costs import record_usage
from intibak_api.documents.antivirus import ScanResult
from intibak_api.documents.extraction import ExtractionOutcome, ProgressCallback
from intibak_api.documents.files import (
    FileRejectedError,
    SanitizedFile,
    sanitize,
    validate_upload,
)
from intibak_api.documents.schemas import TERMINAL_STATUSES
from intibak_api.models.entities import Application, Document, Extraction
from intibak_api.storage.base import (
    CLEAN_PREFIX,
    QUARANTINE_PREFIX,
    ObjectNotFoundError,
    ObjectStorage,
)

logger = logging.getLogger("intibak_api.documents")


class Scanner(Protocol):
    def scan(self, data: bytes) -> ScanResult: ...


class Extractor(Protocol):
    def extract(self, file: SanitizedFile, report: ProgressCallback) -> ExtractionOutcome: ...


@dataclass(frozen=True)
class PipelineDeps:
    settings: Settings
    session_factory: sessionmaker[Session]
    storage: ObjectStorage
    scanner: Scanner
    extractor: Extractor


def _set(db: Session, document: Document, **values: object) -> None:
    for name, value in values.items():
        setattr(document, name, value)
    db.commit()


def _reject(db: Session, document: Document, storage: ObjectStorage, code: str) -> str:
    if document.storage_key:
        storage.delete(document.storage_key)
    _set(db, document, status="rejected", error_code=code, storage_key=None, progress=100)
    logger.info("document_rejected", extra={"document_id": str(document.id), "code": code})
    return "rejected"


def _owner_id(db: Session, document: Document) -> UUID:
    return db.execute(
        select(Application.user_id).where(Application.id == document.application_id)
    ).scalar_one()


def _find_duplicate(db: Session, document: Document, digest: str) -> Document | None:
    """Same bytes already processed for the same student: reuse instead of re-running OCR/LLM."""
    return db.scalar(
        select(Document)
        .join(Application, Application.id == Document.application_id)
        .where(Document.content_sha256 == digest)
        .where(Document.id != document.id)
        .where(Document.status == "processed")
        .where(Document.deleted_at.is_(None))
        .where(Application.user_id == _owner_id(db, document))
        .order_by(Document.created_at.desc())
        .limit(1)
    )


def _latest_extraction(db: Session, document_id: UUID) -> Extraction | None:
    return db.scalar(
        select(Extraction)
        .where(Extraction.document_id == document_id)
        .where(Extraction.deleted_at.is_(None))
        .order_by(Extraction.created_at.desc())
        .limit(1)
    )


def process_document(deps: PipelineDeps, document_id: UUID) -> str:
    """Scan -> sanitize -> extract. Safe to re-run: finished documents are left untouched."""
    settings, storage = deps.settings, deps.storage
    with deps.session_factory() as db:
        document = db.get(Document, document_id)
        if document is None or document.deleted_at is not None:
            return "missing"
        if document.status in TERMINAL_STATUSES:
            return document.status
        if not document.storage_key or not document.content_type:
            return _reject(db, document, storage, "upload_missing")

        _set(db, document, status="scanning", progress=10, error_code=None)
        try:
            data = storage.get(document.storage_key)
        except ObjectNotFoundError:
            return _reject(db, document, storage, "upload_missing")
        try:
            content_type = validate_upload(data, document.content_type, settings.upload_max_bytes)
        except FileRejectedError as exc:
            return _reject(db, document, storage, exc.code)

        digest = hashlib.sha256(data).hexdigest()
        _set(db, document, content_sha256=digest, size_bytes=len(data))

        verdict = deps.scanner.scan(data)
        if not verdict.clean:
            quarantine_key = f"{QUARANTINE_PREFIX}{document.id}"
            storage.put(quarantine_key, data, content_type)
            storage.delete(document.storage_key)
            append_audit_log(
                db,
                action="document.quarantined",
                resource_type="document",
                resource_id=str(document.id),
                details={"signature": verdict.signature or "unknown"},
            )
            _set(
                db,
                document,
                status="quarantined",
                scan_status="quarantined",
                storage_key=quarantine_key,
                error_code="malware_detected",
                progress=100,
            )
            return "quarantined"
        _set(db, document, scan_status="clean", status="processing", progress=30)

        try:
            clean = sanitize(
                data,
                content_type,
                max_pages=settings.upload_max_pages,
                max_image_pixels=settings.upload_max_image_pixels,
            )
        except FileRejectedError as exc:
            return _reject(db, document, storage, exc.code)
        clean_key = f"{CLEAN_PREFIX}{document.id}"
        storage.put(clean_key, clean.data, clean.content_type)
        if document.storage_key != clean_key:
            storage.delete(document.storage_key)
        _set(db, document, storage_key=clean_key, page_count=clean.page_count, progress=50)

        duplicate = _find_duplicate(db, document, digest)
        previous = _latest_extraction(db, duplicate.id) if duplicate else None
        if duplicate is not None and previous is not None:
            outcome = ExtractionOutcome(
                text=duplicate.raw_text or "",
                readability=float(duplicate.readability_score or 0),
                payload={**previous.payload, "reused_from": str(duplicate.id)},
                confidence=float(previous.confidence or 0),
                needs_review=previous.needs_review,
                version=previous.extractor_version,
            )
        else:
            outcome = deps.extractor.extract(
                clean, lambda value: _set(db, document, progress=value)
            )

        db.add(
            Extraction(
                document_id=document.id,
                extractor_version=outcome.version,
                payload=outcome.payload,
                confidence=outcome.confidence,
                needs_review=outcome.needs_review,
            )
        )
        append_audit_log(
            db,
            action="document.processed",
            resource_type="document",
            resource_id=str(document.id),
            details={"reused": duplicate is not None and previous is not None},
        )
        _set(
            db,
            document,
            raw_text=outcome.text,
            readability_score=outcome.readability,
            needs_review=outcome.needs_review,
            status="processed",
            progress=100,
        )
        record_usage(
            db,
            application_id=document.application_id,
            kind="ocr",
            units=int(document.page_count or 1),
            unit_name="page",
            provider="local",
            settings=settings,
        )
        db.commit()
        return "processed"


def mark_failed(deps: PipelineDeps, document_id: UUID, code: str = "processing_failed") -> None:
    with deps.session_factory() as db:
        document = db.get(Document, document_id)
        if document is None or document.status in TERMINAL_STATUSES:
            return
        _set(db, document, status="failed", error_code=code, progress=100)
