"""Bulk syllabus indexing. Student application documents are never written to Qdrant."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from intibak_api.config import Settings
from intibak_api.models.entities import Course, Institution, Program, Syllabus
from intibak_api.rag.cache import EmbeddingCache, embed_with_cache
from intibak_api.rag.chunking import Chunk, SyllabusMeta, chunk_syllabus
from intibak_api.rag.embeddings import EmbeddingProvider
from intibak_api.rag.store import SyllabusStore

_YEAR_RE = re.compile(r"(\d{4})")
_TR_CHARS = frozenset("çğıöşüÇĞİÖŞÜ")


class StudentDocumentIndexError(ValueError):
    """Raised when indexing is attempted for an application/student document."""


@dataclass(frozen=True)
class IndexReport:
    syllabi: int
    chunks: int
    collection: str


def detect_lang(text: str) -> str:
    if any(char in _TR_CHARS for char in text) or "hafta" in text.casefold():
        return "tr"
    return "en"


def academic_year_int(value: str | None) -> int:
    if not value:
        return 0
    match = _YEAR_RE.search(value)
    return int(match.group(1)) if match else 0


def refuse_student_document(source: str) -> None:
    if source != "syllabus_catalog":
        raise StudentDocumentIndexError("student application documents are not indexed")


def index_catalog(
    session: Session,
    store: SyllabusStore,
    provider: EmbeddingProvider,
    cache: EmbeddingCache,
    settings: Settings,
    *,
    attach_alias: bool = True,
) -> IndexReport:
    refuse_student_document("syllabus_catalog")
    collection = store.ensure_collection(attach_alias=attach_alias)
    rows = session.execute(
        select(Syllabus, Course, Program, Institution)
        .join(Course, Syllabus.course_id == Course.id)
        .join(Program, Course.program_id == Program.id)
        .join(Institution, Program.institution_id == Institution.id)
        .where(Syllabus.deleted_at.is_(None))
        .where(Course.deleted_at.is_(None))
        .where(Program.deleted_at.is_(None))
        .where(Institution.deleted_at.is_(None))
    ).all()
    indexed_syllabi = 0
    indexed_chunks = 0
    batch_size = settings.rag_index_batch_size
    pending_chunks: list[Chunk] = []
    for syllabus, course, program, institution in rows:
        content = (syllabus.content or "").strip()
        if not content:
            continue
        meta = SyllabusMeta(
            document_id=str(syllabus.id),
            institution_id=str(institution.id),
            department_id=str(program.id),
            year=academic_year_int(syllabus.academic_year),
            lang=detect_lang(content),
            course_code=course.code,
            course_name=course.name,
        )
        chunks = chunk_syllabus(
            content,
            meta,
            max_tokens=settings.rag_chunk_max_tokens,
            overlap_ratio=settings.rag_chunk_overlap_ratio,
        )
        store.delete_document(str(syllabus.id), collection=collection)
        pending_chunks.extend(chunks)
        indexed_syllabi += 1
        if len(pending_chunks) >= batch_size:
            indexed_chunks += _flush(pending_chunks, store, provider, cache, collection)
            pending_chunks = []
    if pending_chunks:
        indexed_chunks += _flush(pending_chunks, store, provider, cache, collection)
    return IndexReport(syllabi=indexed_syllabi, chunks=indexed_chunks, collection=collection)


def _flush(
    chunks: list[Chunk],
    store: SyllabusStore,
    provider: EmbeddingProvider,
    cache: EmbeddingCache,
    collection: str,
) -> int:
    embeddings = embed_with_cache(provider, cache, [chunk.text for chunk in chunks])
    return store.upsert_chunks(chunks, embeddings, collection=collection)
