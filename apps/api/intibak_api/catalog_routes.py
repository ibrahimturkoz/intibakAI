"""Cached catalog and rules reads with ETag."""

from __future__ import annotations

from typing import Annotated, Any, cast

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from intibak_api.agents.rules import load_rule_table
from intibak_api.auth.base import Principal
from intibak_api.auth.deps import get_current_principal
from intibak_api.auth.routes import get_db
from intibak_api.cache import dumps, etag_for
from intibak_api.config import Settings
from intibak_api.models.entities import Course, Program, RegulationRule

router = APIRouter(tags=["catalog"])
Db = Annotated[Session, Depends(get_db)]
Authed = Annotated[Principal, Depends(get_current_principal)]


def _cached_response(request: Request, key: str, payload: dict[str, Any]) -> Response:
    settings = cast(Settings, request.app.state.settings)
    cache = request.app.state.response_cache
    cached = cache.get(key)
    body = cached or dumps(payload)
    if cached is None:
        cache.set(key, body, settings.cache_ttl_seconds)
    etag = etag_for(body)
    headers = {
        "ETag": etag,
        "Cache-Control": f"private, max-age={settings.cache_ttl_seconds}",
    }
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    return Response(content=body, media_type="application/json", headers=headers)


@router.get("/catalog")
def catalog(request: Request, principal: Authed, db: Db) -> Response:
    _ = principal
    programs = db.scalars(select(Program).where(Program.deleted_at.is_(None))).all()
    courses = db.scalars(select(Course).where(Course.deleted_at.is_(None))).all()
    payload = {
        "programs": [
            {"id": str(row.id), "name": row.name, "degree_level": row.degree_level}
            for row in programs
        ],
        "courses": [
            {
                "id": str(row.id),
                "program_id": str(row.program_id),
                "code": row.code,
                "name": row.name,
            }
            for row in courses
        ],
    }
    return _cached_response(request, "intibak:cache:catalog", payload)


@router.get("/rules")
def public_rules(request: Request, principal: Authed, db: Db) -> Response:
    _ = principal
    table = load_rule_table(settings=request.app.state.settings)
    stored = db.scalars(
        select(RegulationRule)
        .where(RegulationRule.deleted_at.is_(None))
        .order_by(RegulationRule.code, RegulationRule.version)
    ).all()
    payload = {
        "yaml_version": table.version,
        "defaults": {
            "max_exempt_ects_ratio": table.defaults.max_exempt_ects_ratio,
            "min_content_overlap_ratio": table.defaults.min_content_overlap_ratio,
        },
        "stored": [
            {
                "code": row.code,
                "version": row.version,
                "title": row.title,
                "is_active": row.is_active,
            }
            for row in stored
        ],
    }
    return _cached_response(request, "intibak:cache:rules", payload)
