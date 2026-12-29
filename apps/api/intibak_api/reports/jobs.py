"""Worker entry for report PDF/Excel generation."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from intibak_api.config import Settings
from intibak_api.reports.service import generate_report_artifacts
from intibak_api.storage.base import ObjectStorage


def process_report(
    settings: Settings,
    factory: sessionmaker[Session],
    storage: ObjectStorage,
    report_id: UUID,
) -> str:
    with factory() as db:
        row = generate_report_artifacts(db, storage, settings, report_id)
        return row.status
