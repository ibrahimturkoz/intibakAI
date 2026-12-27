from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from intibak_api.config import Settings
from intibak_api.models.entities import Application, Course, Institution, Program, Syllabus
from intibak_api.rag.cache import MemoryEmbeddingCache, cache_key, embed_with_cache
from intibak_api.rag.chunking import SyllabusMeta, chunk_syllabus
from intibak_api.rag.embeddings import MockEmbeddingProvider, create_embedding_provider
from intibak_api.rag.evaluate import index_golden, load_golden, measure
from intibak_api.rag.indexer import index_catalog, refuse_student_document
from intibak_api.rag.scope import ScopeError, SearchScope
from intibak_api.rag.search import SyllabusRetriever
from intibak_api.rag.store import SyllabusStore
from qdrant_client import QdrantClient

from auth_helpers import bearer_for, client_for, create_user, make_local_app

GOLDEN = Path(__file__).resolve().parents[3] / "docs" / "urun" / "rag-golden-sentetik.json"


def _memory_retriever() -> tuple[SyllabusRetriever, SyllabusStore, MockEmbeddingProvider]:
    settings = Settings(qdrant_url=":memory:", embedding_provider="mock", reranker_enabled=False)
    provider = MockEmbeddingProvider()
    store = SyllabusStore(QdrantClient(":memory:"), provider, settings.rag_collection_alias)
    store.ensure_collection()
    retriever = SyllabusRetriever(store, provider, MemoryEmbeddingCache(), settings)
    return retriever, store, provider


def test_mock_embeddings_are_deterministic_and_normalized() -> None:
    provider = MockEmbeddingProvider()
    first, second = provider.embed(["döngüler for while", "döngüler for while"])
    assert first.dense == second.dense
    assert first.sparse.indices == second.sparse.indices
    assert abs(sum(value * value for value in first.dense) - 1.0) < 1e-6


def test_production_refuses_mock_and_unpinned_revision() -> None:
    with pytest.raises(Exception, match="production"):
        create_embedding_provider(Settings(app_env="production", embedding_provider="mock"))
    with pytest.raises(Exception, match="REVISION"):
        create_embedding_provider(
            Settings(
                app_env="production",
                embedding_provider="bge_m3",
                embedding_model_revision="",
            )
        )


def test_embedding_cache_reuses_content_hash() -> None:
    provider = MockEmbeddingProvider()
    cache = MemoryEmbeddingCache()
    texts = ["bağlı liste yığın"]
    first = embed_with_cache(provider, cache, texts)
    second = embed_with_cache(provider, cache, texts)
    assert first[0].dense == second[0].dense
    assert cache.get(cache_key(provider, texts[0])) is not None


def test_search_requires_institution_scope() -> None:
    with pytest.raises(ScopeError):
        SearchScope(institution_id="  ")


def test_hybrid_search_and_institution_isolation() -> None:
    retriever, store, provider = _memory_retriever()
    golden = load_golden(GOLDEN)
    index_golden(store, retriever, golden)

    hits_a = retriever.search(
        "BIL101 döngüler for while",
        SearchScope(institution_id="uni-a"),
        limit=5,
    )
    assert hits_a
    assert all(hit.institution_id == "uni-a" for hit in hits_a)
    assert all(hit.document_id != "syl-b-bil101" for hit in hits_a)

    hits_b = retriever.search(
        "BIL101 döngüler for while",
        SearchScope(institution_id="uni-b"),
        limit=5,
    )
    assert hits_b
    assert all(hit.institution_id == "uni-b" for hit in hits_b)
    assert any(hit.document_id == "syl-b-bil101" for hit in hits_b)

    unfiltered = store.client.query_points(
        collection_name=store.active_collection(),
        query=provider.embed(["BIL101 döngüler for while"])[0].dense,
        using="dense",
        limit=10,
    )
    institutions = {str(point.payload.get("institution_id")) for point in unfiltered.points}
    assert institutions == {"uni-a", "uni-b"}


def test_alias_swap_keeps_previous_collection_until_cutover() -> None:
    retriever, store, _provider = _memory_retriever()
    golden = load_golden(GOLDEN)
    index_golden(store, retriever, golden)
    original = store.collection
    store.swap_alias(original)
    assert store.active_collection() == original
    store.ensure_collection(attach_alias=False)
    store.swap_alias()
    assert store.active_collection() == store.collection


def test_student_documents_are_rejected_from_index() -> None:
    with pytest.raises(Exception, match="student"):
        refuse_student_document("application_document")


def test_catalog_indexer_writes_syllabus_payload(tmp_path: Path) -> None:
    app = make_local_app(tmp_path, qdrant_url=":memory:")
    session_factory = app.state.session_factory
    with session_factory() as session:
        institution = Institution(name="Uni A", country_code="TR")
        session.add(institution)
        session.flush()
        program = Program(institution=institution, name="CENG", degree_level="bachelor")
        session.add(program)
        session.flush()
        course = Course(program=program, code="BIL101", name="Programlamaya Giriş", ects=5)
        session.add(course)
        session.flush()
        session.add(
            Syllabus(
                course=course,
                version=1,
                academic_year="2024-2025",
                content="Haftalık Konular\n3. Hafta: Döngüler for while",
            )
        )
        session.commit()
        settings = Settings(qdrant_url=":memory:")
        provider = MockEmbeddingProvider()
        store = SyllabusStore(QdrantClient(":memory:"), provider, settings.rag_collection_alias)
        report = index_catalog(session, store, provider, MemoryEmbeddingCache(), settings)
        assert report.syllabi == 1
        assert report.chunks >= 1
        retriever = SyllabusRetriever(store, provider, MemoryEmbeddingCache(), settings)
        hits = retriever.search(
            "döngüler for while",
            SearchScope(institution_id=str(institution.id)),
        )
        assert hits
        assert hits[0].course_code == "BIL101"


def test_recall_at_5_meets_target_on_synthetic_gold() -> None:
    retriever, store, _provider = _memory_retriever()
    golden = load_golden(GOLDEN)
    index_golden(store, retriever, golden)
    report = measure(retriever, golden, k=5, rerank=False)
    misses = [score.query_id for score in report.queries if not score.hit]
    assert report.recall >= 0.80, f"recall@5={report.recall:.3f} misses={misses}"


def test_search_route_enforces_role_and_institution(tmp_path: Path) -> None:
    app = make_local_app(tmp_path, qdrant_url=":memory:", embedding_provider="mock")
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    chair = create_user(app, "c@bartin.edu.tr", "commission_chair")
    with app.state.session_factory() as session:
        inst_a = Institution(name="Uni A", country_code="TR")
        inst_b = Institution(name="Uni B", country_code="TR")
        session.add_all([inst_a, inst_b])
        session.flush()
        prog_a = Program(institution=inst_a, name="CENG A", degree_level="bachelor")
        prog_b = Program(institution=inst_b, name="CENG B", degree_level="bachelor")
        session.add_all([prog_a, prog_b])
        session.flush()
        application = Application(
            user_id=student,
            source_institution_id=inst_b.id,
            target_program_id=prog_a.id,
            status="submitted",
        )
        session.add(application)
        session.commit()
        application_id = application.id
        inst_a_id = str(inst_a.id)
        inst_b_id = str(inst_b.id)
        prog_a_id = str(prog_a.id)
        prog_b_id = str(prog_b.id)

    settings = Settings(qdrant_url=":memory:")
    provider = MockEmbeddingProvider()
    store = SyllabusStore(QdrantClient(":memory:"), provider, settings.rag_collection_alias)
    store.ensure_collection()
    cache = MemoryEmbeddingCache()
    retriever = SyllabusRetriever(store, provider, cache, settings)
    for document_id, institution_id, department_id, text in (
        ("doc-a", inst_a_id, prog_a_id, "Haftalık Konular\n3. Hafta: Döngüler for while"),
        ("doc-b", inst_b_id, prog_b_id, "Haftalık Konular\n3. Hafta: Döngüler for while"),
    ):
        chunks = chunk_syllabus(
            text,
            SyllabusMeta(document_id, institution_id, department_id, 2024, "tr", "BIL101", "Prog"),
        )
        store.upsert_chunks(chunks, provider.embed([chunk.text for chunk in chunks]))
    app.state.rag = type("Rag", (), {"retriever": retriever, "store": store})()

    client: TestClient = client_for(app)
    denied = client.post(
        "/rag/search",
        json={"query": "döngüler for while", "application_id": str(application_id)},
        headers=bearer_for(app, student),
    )
    assert denied.status_code == 403

    allowed = client.post(
        "/rag/search",
        json={"query": "döngüler for while", "application_id": str(application_id)},
        headers=bearer_for(app, chair),
    )
    assert allowed.status_code == 200
    body = allowed.json()
    assert body["institution_id"] == inst_a_id
    assert body["hits"]
    assert all(hit["document_id"] == "doc-a" for hit in body["hits"])

    missing = client.post(
        "/rag/search",
        json={"query": "döngüler", "application_id": str(uuid4())},
        headers=bearer_for(app, chair),
    )
    assert missing.status_code == 404
