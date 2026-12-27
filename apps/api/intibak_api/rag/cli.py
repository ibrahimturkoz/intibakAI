"""Syllabus index operations: ensure, bulk index, reindex, alias swap."""

from __future__ import annotations

import argparse

from intibak_api.config import get_settings
from intibak_api.db import make_engine, make_session_factory
from intibak_api.rag.cache import RedisEmbeddingCache
from intibak_api.rag.embeddings import create_embedding_provider
from intibak_api.rag.indexer import index_catalog
from intibak_api.rag.store import SyllabusStore, create_qdrant_client


def main() -> None:
    parser = argparse.ArgumentParser(description="IntibakAI syllabus indexing")
    parser.add_argument("command", choices=("ensure", "index", "reindex", "swap-alias"))
    args = parser.parse_args()
    settings = get_settings()
    provider = create_embedding_provider(settings)
    store = SyllabusStore(create_qdrant_client(settings), provider, settings.rag_collection_alias)
    cache = RedisEmbeddingCache(settings.redis_url, settings.embedding_cache_ttl_days)

    if args.command == "ensure":
        collection = store.ensure_collection()
        print(f"collection={collection} alias={settings.rag_collection_alias}")
        return

    engine = make_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
    )
    session_factory = make_session_factory(engine)

    if args.command == "index":
        with session_factory() as session:
            report = index_catalog(session, store, provider, cache, settings)
        print(
            "indexed "
            f"syllabi={report.syllabi} chunks={report.chunks} "
            f"collection={report.collection}"
        )
        return

    if args.command == "reindex":
        # Build the new collection beside the live alias; swap only after recall passes.
        with session_factory() as session:
            report = index_catalog(session, store, provider, cache, settings, attach_alias=False)
        print(
            "reindex_ready "
            f"collection={report.collection} syllabi={report.syllabi} chunks={report.chunks}"
        )
        print("next: run recall eval, then `swap-alias`")
        return

    store.ensure_collection(attach_alias=False)
    store.swap_alias()
    print(f"alias={settings.rag_collection_alias} collection={store.collection}")


if __name__ == "__main__":
    main()
