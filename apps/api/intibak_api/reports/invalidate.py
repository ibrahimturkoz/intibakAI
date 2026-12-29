"""Mark system report copies invalid when the commission decision changes."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from intibak_api.models.entities import Application, Report

PENDING = "pending"
READY = "ready"
SUPERSEDED = "superseded"


def invalidate_application_reports(db: Session, application: Application) -> None:
    rows = db.scalars(
        select(Report)
        .where(Report.application_id == application.id)
        .where(Report.deleted_at.is_(None))
        .where(Report.status.in_((PENDING, READY)))
    ).all()
    now = datetime.now(UTC)
    for row in rows:
        row.status = SUPERSEDED
        row.superseded_at = now
