from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ReportOut(BaseModel):
    id: UUID
    application_id: UUID
    version: int
    status: str
    content_sha256: str | None
    created_at: datetime
    copy_scope: str
    official_archive: str
    ai_disclaimer: str


class PublicVerifyOut(BaseModel):
    report_id: UUID
    content_sha256: str | None
    status: str


class PublicVerifyUploadOut(PublicVerifyOut):
    matches: bool
