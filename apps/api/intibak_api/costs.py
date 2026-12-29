"""Record per-application OCR/LLM usage. Unit prices stay in config (md. 37)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from intibak_api.config import Settings
from intibak_api.models.entities import UsageCost


def record_usage(
    db: Session,
    *,
    application_id: UUID,
    kind: str,
    units: int,
    unit_name: str,
    provider: str,
    settings: Settings,
) -> UsageCost:
    price = settings.ocr_page_cost_usd if kind == "ocr" else settings.llm_token_cost_usd
    row = UsageCost(
        application_id=application_id,
        kind=kind,
        units=max(units, 0),
        unit_name=unit_name,
        estimated_usd=round(max(units, 0) * price, 6),
        provider=provider,
    )
    db.add(row)
    return row


def daily_estimated_usd(db: Session) -> float:
    start = datetime.now(UTC) - timedelta(days=1)
    total = db.scalar(
        select(func.coalesce(func.sum(UsageCost.estimated_usd), 0)).where(
            UsageCost.created_at >= start
        )
    )
    return float(total or 0)


def daily_limit_reached(db: Session, settings: Settings) -> bool:
    if settings.llm_daily_cost_limit <= 0:
        return False
    return daily_estimated_usd(db) >= settings.llm_daily_cost_limit


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4) if text else 0
