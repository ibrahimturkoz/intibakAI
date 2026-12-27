"""Server-side Qdrant filters. Client-supplied institution ids are never trusted."""

from __future__ import annotations

from dataclasses import dataclass

from qdrant_client.http import models


class ScopeError(ValueError):
    """Raised when a search is attempted without a resolved institution scope."""


@dataclass(frozen=True)
class SearchScope:
    institution_id: str
    department_id: str | None = None
    year: int | None = None
    lang: str | None = None

    def __post_init__(self) -> None:
        if not self.institution_id.strip():
            raise ScopeError("institution_id is required for syllabus search")


def qdrant_filter(scope: SearchScope) -> models.Filter:
    must: list[models.Condition] = [
        models.FieldCondition(
            key="institution_id",
            match=models.MatchValue(value=scope.institution_id),
        )
    ]
    if scope.department_id:
        must.append(
            models.FieldCondition(
                key="department_id",
                match=models.MatchValue(value=scope.department_id),
            )
        )
    if scope.year is not None:
        must.append(models.FieldCondition(key="year", match=models.MatchValue(value=scope.year)))
    if scope.lang:
        must.append(models.FieldCondition(key="lang", match=models.MatchValue(value=scope.lang)))
    return models.Filter(must=must)
