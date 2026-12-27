from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal
from intibak_api.auth.routes import get_db
from intibak_api.authz.rbac import Permission, require_permission
from intibak_api.config import Settings
from intibak_api.models.entities import Application, Institution, Program
from intibak_api.rag.runtime import RagRuntime, build_runtime
from intibak_api.rag.scope import ScopeError, SearchScope
from intibak_api.rag.search import SearchHit

router = APIRouter(tags=["rag"])

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

CanReview = Annotated[Principal, Depends(require_permission(Permission.APPLICATION_REVIEW))]
Db = Annotated[Session, Depends(get_db)]


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    application_id: UUID
    department_id: UUID | None = None
    year: int | None = Field(default=None, ge=1990, le=2100)
    lang: str | None = Field(default=None, pattern="^(tr|en)$")
    limit: int | None = Field(default=None, ge=1, le=20)


class SearchHitOut(BaseModel):
    score: float
    text: str
    document_id: str
    course_code: str
    course_name: str
    section: str
    week: int | None
    chunk_index: int


class SearchResponse(BaseModel):
    hits: list[SearchHitOut]
    institution_id: str


def _settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def _runtime(request: Request) -> RagRuntime:
    runtime = getattr(request.app.state, "rag", None)
    if runtime is None:
        try:
            runtime = build_runtime(_settings(request))
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Syllabus search is unavailable",
            ) from exc
        request.app.state.rag = runtime
    return cast(RagRuntime, runtime)


def _hit_out(hit: SearchHit) -> SearchHitOut:
    return SearchHitOut(
        score=hit.score,
        text=hit.text,
        document_id=hit.document_id,
        course_code=hit.course_code,
        course_name=hit.course_name,
        section=hit.section,
        week=hit.week,
        chunk_index=hit.chunk_index,
    )


@router.post("/rag/search", response_model=SearchResponse)
def search_syllabi(
    body: SearchRequest,
    request: Request,
    principal: CanReview,
    db: Db,
) -> SearchResponse:
    application = db.get(Application, body.application_id)
    if application is None or application.deleted_at is not None:
        raise _NOT_FOUND
    if application.target_program_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Application has no target program",
        )
    program = db.get(Program, application.target_program_id)
    if program is None or program.deleted_at is not None:
        raise _NOT_FOUND
    institution = db.get(Institution, program.institution_id)
    if institution is None or institution.deleted_at is not None:
        raise _NOT_FOUND
    department_id = str(body.department_id) if body.department_id else None
    if body.department_id is not None:
        department = db.get(Program, body.department_id)
        if department is None or department.institution_id != institution.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Department is outside the application institution",
            )
    try:
        scope = SearchScope(
            institution_id=str(institution.id),
            department_id=department_id,
            year=body.year,
            lang=body.lang,
        )
    except ScopeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    hits = _runtime(request).retriever.search(body.query, scope, limit=body.limit)
    leaked = [hit for hit in hits if hit.institution_id != scope.institution_id]
    if leaked:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search isolation check failed",
        )
    append_audit_log(
        db,
        action="rag.search",
        resource_type="application",
        resource_id=str(application.id),
        actor_user_id=principal.user_id,
        details={"hit_count": len(hits), "institution_id": scope.institution_id},
    )
    db.commit()
    return SearchResponse(
        hits=[_hit_out(hit) for hit in hits],
        institution_id=scope.institution_id,
    )
