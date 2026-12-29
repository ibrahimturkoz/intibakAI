from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from intibak_api.documents.files import ContentType
from intibak_api.models.entities import Document

DocumentStatus = Literal[
    "pending_upload",
    "queued",
    "scanning",
    "processing",
    "processed",
    "quarantined",
    "rejected",
    "failed",
]
TERMINAL_STATUSES: frozenset[str] = frozenset({"processed", "quarantined", "rejected", "failed"})
ReadabilityLevel = Literal["good", "fair", "poor"]

GOOD_READABILITY = 0.85
FAIR_READABILITY = 0.6


def readability_level(score: float | None) -> ReadabilityLevel | None:
    if score is None:
        return None
    if score >= GOOD_READABILITY:
        return "good"
    if score >= FAIR_READABILITY:
        return "fair"
    return "poor"


class UploadUrlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_type: ContentType
    size_bytes: int = Field(gt=0)
    doc_type: Literal["transcript", "syllabus"] = "transcript"


class UploadUrlResponse(BaseModel):
    document_id: UUID
    upload_url: str
    fields: dict[str, str]
    expires_at: datetime
    max_bytes: int


class ExtractionOut(BaseModel):
    document_id: UUID
    extractor_version: str
    confidence: float | None
    needs_review: bool
    created_at: datetime
    payload: dict[str, Any]


class DocumentOut(BaseModel):
    id: UUID
    application_id: UUID
    doc_type: str
    status: str
    scan_status: str
    progress: int
    page_count: int | None
    size_bytes: int | None
    readability_score: float | None
    readability_level: ReadabilityLevel | None
    needs_review: bool
    error_code: str | None
    job_id: str | None = None

    @classmethod
    def of(cls, document: Document) -> "DocumentOut":
        raw_score = document.readability_score
        score = float(raw_score) if raw_score is not None else None
        return cls(
            id=document.id,
            application_id=document.application_id,
            doc_type=document.doc_type,
            status=document.status,
            scan_status=document.scan_status,
            progress=document.progress,
            page_count=document.page_count,
            size_bytes=document.size_bytes,
            readability_score=score,
            readability_level=readability_level(score),
            needs_review=document.needs_review,
            error_code=document.error_code,
            job_id=f"process_document:{document.id}",
        )
