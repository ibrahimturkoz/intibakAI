"""recall@k measurement on a syllabus retrieval golden set."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from intibak_api.config import Settings, get_settings
from intibak_api.rag.cache import MemoryEmbeddingCache
from intibak_api.rag.chunking import SyllabusMeta, chunk_syllabus
from intibak_api.rag.embeddings import create_embedding_provider
from intibak_api.rag.runtime import build_runtime
from intibak_api.rag.scope import SearchScope
from intibak_api.rag.search import BgeReranker, SyllabusRetriever
from intibak_api.rag.store import SyllabusStore, create_qdrant_client


@dataclass(frozen=True)
class QueryScore:
    query_id: str
    hit: bool
    rank: int | None


@dataclass(frozen=True)
class RecallReport:
    k: int
    recall: float
    hits: int
    total: int
    rerank: bool
    embedding_provider: str
    embedding_model: str
    embedding_revision: str
    queries: list[QueryScore]


def load_golden(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("golden set must be a JSON object")
    return data


def index_golden(
    store: SyllabusStore, retriever: SyllabusRetriever, golden: dict[str, Any]
) -> None:
    store.ensure_collection()
    chunks = []
    for syllabus in golden["syllabi"]:
        meta = SyllabusMeta(
            document_id=str(syllabus["document_id"]),
            institution_id=str(syllabus["institution_id"]),
            department_id=str(syllabus["department_id"]),
            year=int(syllabus["year"]),
            lang=str(syllabus["lang"]),
            course_code=str(syllabus["course_code"]),
            course_name=str(syllabus["course_name"]),
        )
        chunks.extend(chunk_syllabus(str(syllabus["content"]), meta))
    embeddings = retriever.provider.embed([chunk.text for chunk in chunks])
    store.upsert_chunks(chunks, embeddings)


def _is_relevant(hit_payload: dict[str, Any], query: dict[str, Any]) -> bool:
    if hit_payload.get("document_id") not in query["relevant_document_ids"]:
        return False
    weeks = query.get("relevant_weeks")
    if weeks:
        return hit_payload.get("week") in weeks
    return True


def measure(
    retriever: SyllabusRetriever,
    golden: dict[str, Any],
    *,
    k: int,
    rerank: bool,
) -> RecallReport:
    scores: list[QueryScore] = []
    for query in golden["queries"]:
        hits = retriever.search(
            str(query["query"]),
            SearchScope(institution_id=str(query["institution_id"])),
            limit=k,
            rerank=rerank,
        )
        rank = next(
            (index for index, hit in enumerate(hits, start=1) if _is_relevant(hit.payload, query)),
            None,
        )
        scores.append(QueryScore(query_id=str(query["id"]), hit=rank is not None, rank=rank))
    total = len(scores)
    hit_count = sum(1 for score in scores if score.hit)
    recall = hit_count / total if total else 0.0
    return RecallReport(
        k=k,
        recall=recall,
        hits=hit_count,
        total=total,
        rerank=rerank,
        embedding_provider=retriever.provider.name,
        embedding_model=retriever.provider.model,
        embedding_revision=retriever.provider.revision,
        queries=scores,
    )


def to_markdown(report: RecallReport, *, golden_name: str, target: float) -> str:
    status = "karşılandı" if report.recall >= target else "hedefin altında"
    lines = [
        "# RAG recall ölçümü",
        "",
        f"- Altın set: `{golden_name}`",
        f"- Embedding: `{report.embedding_provider}` / "
        f"`{report.embedding_model}` @ `{report.embedding_revision}`",
        f"- k: {report.k}",
        f"- rerank: {str(report.rerank).lower()}",
        f"- recall@{report.k}: {report.recall:.3f} ({report.hits}/{report.total})",
        f"- hedef: {target:.2f} → {status}",
        "",
        "| Sorgu | İsabet | Sıra |",
        "|---|---|---|",
    ]
    for score in report.queries:
        lines.append(
            f"| {score.query_id} | {'evet' if score.hit else 'hayır'} | {score.rank or '-'} |"
        )
    return "\n".join(lines) + "\n"


def run_memory_eval(settings: Settings, golden_path: Path, *, rerank: bool) -> RecallReport:
    memory = settings.model_copy(update={"qdrant_url": ":memory:"})
    provider = create_embedding_provider(memory)
    client = create_qdrant_client(memory)
    store = SyllabusStore(client, provider, memory.rag_collection_alias)
    reranker = BgeReranker(memory) if rerank else None
    retriever = SyllabusRetriever(
        store, provider, MemoryEmbeddingCache(), memory, reranker=reranker
    )
    golden = load_golden(golden_path)
    index_golden(store, retriever, golden)
    return measure(retriever, golden, k=memory.rag_recall_k, rerank=rerank)


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure syllabus retrieval recall@k")
    parser.add_argument("--golden", required=True, type=Path)
    parser.add_argument("--rerank", action="store_true")
    parser.add_argument(
        "--live", action="store_true", help="use configured Qdrant instead of memory"
    )
    args = parser.parse_args()
    settings = get_settings()
    if args.live:
        runtime = build_runtime(settings)
        golden = load_golden(args.golden)
        index_golden(runtime.store, runtime.retriever, golden)
        report = measure(runtime.retriever, golden, k=settings.rag_recall_k, rerank=args.rerank)
    else:
        report = run_memory_eval(settings, args.golden, rerank=args.rerank)
    print(to_markdown(report, golden_name=args.golden.name, target=settings.rag_recall_min))
    if report.recall < settings.rag_recall_min:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
