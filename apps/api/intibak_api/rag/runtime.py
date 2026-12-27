"""Lazy RAG wiring for the API process."""

from __future__ import annotations

from dataclasses import dataclass

from intibak_api.config import Settings
from intibak_api.rag.cache import EmbeddingCache, MemoryEmbeddingCache, RedisEmbeddingCache
from intibak_api.rag.embeddings import EmbeddingProvider, create_embedding_provider
from intibak_api.rag.search import BgeReranker, SyllabusRetriever
from intibak_api.rag.store import SyllabusStore, create_qdrant_client


@dataclass
class RagRuntime:
    store: SyllabusStore
    retriever: SyllabusRetriever
    provider: EmbeddingProvider
    cache: EmbeddingCache


def build_cache(settings: Settings) -> EmbeddingCache:
    if settings.qdrant_url == ":memory:" or settings.app_env == "development":
        try:
            cache = RedisEmbeddingCache(settings.redis_url, settings.embedding_cache_ttl_days)
            cache.ping()
            return cache
        except Exception:
            return MemoryEmbeddingCache()
    return RedisEmbeddingCache(settings.redis_url, settings.embedding_cache_ttl_days)


def build_runtime(settings: Settings) -> RagRuntime:
    provider = create_embedding_provider(settings)
    client = create_qdrant_client(settings)
    store = SyllabusStore(client, provider, settings.rag_collection_alias)
    store.ensure_collection()
    cache = build_cache(settings)
    reranker = BgeReranker(settings) if settings.reranker_enabled else None
    retriever = SyllabusRetriever(store, provider, cache, settings, reranker=reranker)
    return RagRuntime(store=store, retriever=retriever, provider=provider, cache=cache)
