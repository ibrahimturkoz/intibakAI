"""Worker entry: agent recommendation stays a suggestion; the application is never dropped."""

from __future__ import annotations

import logging
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from intibak_api.applications.service import finish_recommendation
from intibak_api.config import Settings
from intibak_api.llm.factory import create_llm_provider
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.llm.resilient import ResilientLLMProvider
from intibak_api.models.entities import Application

logger = logging.getLogger("intibak_api.applications")


def process_recommendation(
    settings: Settings,
    factory: sessionmaker[Session],
    application_id: UUID,
) -> str:
    with factory() as db:
        application = db.get(Application, application_id)
        if application is None or application.deleted_at is not None:
            return "missing"
        if application.status == "draft":
            return "cancelled"
        if application.status not in {"queued", "processing"}:
            # A late or duplicate job must not reopen a reviewed application.
            return "ready" if application.recommendation_payload else "cancelled"
        application.status = "processing"
        db.commit()
        llm = ResilientLLMProvider(create_llm_provider(settings), settings)
        try:
            finish_recommendation(db, application, settings, llm=llm)
            return "ready"
        except Exception:
            logger.exception("recommend_failed application_id=%s", application_id)
            db.rollback()
            application = db.get(Application, application_id)
            if application is None or application.status == "draft":
                return "cancelled"
            try:
                finish_recommendation(db, application, settings, llm=MockLLMProvider())
                return "ready_mock"
            except Exception:
                logger.exception("recommend_mock_failed application_id=%s", application_id)
                db.rollback()
                application = db.get(Application, application_id)
                if application is not None and application.status != "draft":
                    application.status = "queued"
                    db.commit()
                return "queued"
