"""RAG boundary: student uploads stay on the application; closed packages stay out."""

from __future__ import annotations

from intibak_api.rag.indexer import StudentDocumentIndexError, refuse_student_document

ALLOWED_INDEX_SOURCES = frozenset({"syllabus_catalog", "public_baru", "public_regulation"})


class ClosedPackageError(ValueError):
    """Raised when a non-public faculty package is offered for indexing."""


def assert_index_source(source: str, *, faculty_permission: bool = False) -> None:
    if source in {"student_upload", "application_document", "transcript"}:
        refuse_student_document(source)
    if source == "closed_faculty_package" and not faculty_permission:
        raise ClosedPackageError(
            "faculty permission is unresolved; closed packages are not indexed"
        )
    if source not in ALLOWED_INDEX_SOURCES:
        raise StudentDocumentIndexError(f"source {source!r} is not an allowed RAG index source")


def student_upload_stays_local(application_id: str, document_id: str) -> dict[str, str]:
    return {
        "application_id": application_id,
        "document_id": document_id,
        "training": "forbidden",
        "publish": "forbidden",
        "rag_index": "forbidden",
    }
