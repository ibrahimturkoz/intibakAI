"""Hybrid syllabus retrieval with mandatory institution filters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from qdrant_client.http import models

from intibak_api.config import Settings
from intibak_api.llm.pii_redactor import PIIRedactor
from intibak_api.rag.cache import EmbeddingCache, embed_with_cache
from intibak_api.rag.embeddings import EmbeddingProvider
from intibak_api.rag.scope import SearchScope, qdrant_filter
from intibak_api.rag.store import DENSE_VECTOR, SPARSE_VECTOR, SyllabusStore


@dataclass(frozen=True)
class SearchHit:
    score: float
    text: str
    document_id: str
    institution_id: str
    department_id: str
    course_code: str
    course_name: str
    section: str
    week: int | None
    chunk_index: int
    payload: dict[str, Any]


class Reranker(Protocol):
    def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]: ...


class BgeReranker:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model: Any = None

    def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        if not hits:
            return []
        model = self._load()
        scores = model.compute_score([[query, hit.text] for hit in hits], normalize=True)
        if isinstance(scores, float):
            scored = [scores]
        else:
            scored = [float(score) for score in scores]
        ranked = [
            SearchHit(
                score=score,
                text=hit.text,
                document_id=hit.document_id,
                institution_id=hit.institution_id,
                department_id=hit.department_id,
                course_code=hit.course_code,
                course_name=hit.course_name,
                section=hit.section,
                week=hit.week,
                chunk_index=hit.chunk_index,
                payload=hit.payload,
            )
            for hit, score in zip(hits, scored, strict=True)
        ]
        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked

    def _load(self) -> Any:
        if self._model is not None:
            return self._model
        try:
            from FlagEmbedding import FlagReranker
            from huggingface_hub import snapshot_download
        except ImportError as exc:
            raise RuntimeError("Reranker requires the api extra 'ml'") from exc
        revision = self._settings.reranker_model_revision
        model_name = self._settings.reranker_model
        model_path = (
            snapshot_download(repo_id=model_name, revision=revision) if revision else model_name
        )
        self._model = FlagReranker(model_path, use_fp16=False)
        return self._model


class SyllabusRetriever:
    def __init__(
        self,
        store: SyllabusStore,
        provider: EmbeddingProvider,
        cache: EmbeddingCache,
        settings: Settings,
        reranker: Reranker | None = None,
        redactor: PIIRedactor | None = None,
    ) -> None:
        self.store = store
        self.provider = provider
        self.cache = cache
        self.settings = settings
        self.reranker = reranker
        self.redactor = redactor or PIIRedactor()

    def search(
        self,
        query: str,
        scope: SearchScope,
        *,
        limit: int | None = None,
        rerank: bool | None = None,
    ) -> list[SearchHit]:
        cleaned = self.redactor.redact_text(query).strip()
        if not cleaned:
            return []
        top_k = limit or self.settings.rag_top_k
        use_rerank = self.settings.reranker_enabled if rerank is None else rerank
        prefetch = (
            self.settings.rag_rerank_top_n if use_rerank else self.settings.rag_prefetch_limit
        )
        embedding = embed_with_cache(self.provider, self.cache, [cleaned])[0]
        flt = qdrant_filter(scope)
        collection = self.store.active_collection()
        response = self.store.client.query_points(
            collection_name=collection,
            prefetch=[
                models.Prefetch(
                    query=embedding.dense,
                    using=DENSE_VECTOR,
                    limit=prefetch,
                    filter=flt,
                ),
                models.Prefetch(
                    query=models.SparseVector(
                        indices=embedding.sparse.indices,
                        values=embedding.sparse.values,
                    ),
                    using=SPARSE_VECTOR,
                    limit=prefetch,
                    filter=flt,
                ),
            ],
            query=models.RrfQuery(rrf=models.Rrf()),
            query_filter=flt,
            limit=prefetch if use_rerank else top_k,
            with_payload=True,
        )
        hits = [_hit_from_point(point) for point in response.points]
        hits = [hit for hit in hits if hit.institution_id == scope.institution_id]
        if use_rerank and self.reranker is not None:
            hits = self.reranker.rerank(cleaned, hits)
        return hits[:top_k]


def _hit_from_point(point: Any) -> SearchHit:
    payload = dict(point.payload or {})
    week = payload.get("week")
    return SearchHit(
        score=float(point.score or 0.0),
        text=str(payload.get("text", "")),
        document_id=str(payload.get("document_id", "")),
        institution_id=str(payload.get("institution_id", "")),
        department_id=str(payload.get("department_id", "")),
        course_code=str(payload.get("course_code", "")),
        course_name=str(payload.get("course_name", "")),
        section=str(payload.get("section", "")),
        week=int(week) if week is not None else None,
        chunk_index=int(payload.get("chunk_index", 0)),
        payload=payload,
    )
