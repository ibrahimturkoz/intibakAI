"""Queued syllabus indexing. Qdrant outage leaves the catalog in the database."""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session, sessionmaker

from intibak_api.config import Settings
from intibak_api.rag.cache import RedisEmbeddingCache
from intibak_api.rag.embeddings import create_embedding_provider
from intibak_api.rag.indexer import index_catalog
from intibak_api.rag.runtime import build_cache
from intibak_api.rag.store import SyllabusStore, create_qdrant_client

logger = logging.getLogger("intibak_api.rag")


def process_rag_index(settings: Settings, factory: sessionmaker[Session]) -> str:
    try:
        provider = create_embedding_provider(settings)
        store = SyllabusStore(
            create_qdrant_client(settings), provider, settings.rag_collection_alias
        )
        cache = build_cache(settings)
        if not isinstance(cache, RedisEmbeddingCache) and settings.app_env != "development":
            cache = build_cache(settings)
        with factory() as session:
            report = index_catalog(session, store, provider, cache, settings)
        return f"indexed:{report.syllabi}"
    except Exception:
        logger.exception("rag_index_unavailable")
        return "queued"
