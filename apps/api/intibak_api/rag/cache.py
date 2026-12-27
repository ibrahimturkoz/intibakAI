"""Embedding cache keyed by model identity + content hash."""

from __future__ import annotations

import hashlib
import json
from typing import Protocol

from redis import Redis
from redis.exceptions import RedisError

from intibak_api.rag.embeddings import Embedding, EmbeddingProvider, SparseEmbedding


class EmbeddingCache(Protocol):
    def get(self, key: str) -> Embedding | None: ...

    def set(self, key: str, embedding: Embedding) -> None: ...


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cache_key(provider: EmbeddingProvider, text: str) -> str:
    digest = content_hash(text)
    return f"intibak:emb:{provider.model}:{provider.revision}:{digest}"


def _dump(embedding: Embedding) -> str:
    return json.dumps(
        {
            "dense": embedding.dense,
            "sparse_indices": embedding.sparse.indices,
            "sparse_values": embedding.sparse.values,
        }
    )


def _load(raw: str) -> Embedding:
    payload = json.loads(raw)
    return Embedding(
        dense=[float(value) for value in payload["dense"]],
        sparse=SparseEmbedding(
            indices=[int(value) for value in payload["sparse_indices"]],
            values=[float(value) for value in payload["sparse_values"]],
        ),
    )


class MemoryEmbeddingCache:
    def __init__(self) -> None:
        self._store: dict[str, Embedding] = {}

    def get(self, key: str) -> Embedding | None:
        return self._store.get(key)

    def set(self, key: str, embedding: Embedding) -> None:
        self._store[key] = embedding


class RedisEmbeddingCache:
    def __init__(self, redis_url: str, ttl_days: int) -> None:
        self._client = Redis.from_url(redis_url, decode_responses=True)
        self._ttl_seconds = ttl_days * 24 * 60 * 60

    def get(self, key: str) -> Embedding | None:
        try:
            raw = self._client.get(key)
        except RedisError:
            return None
        if not raw:
            return None
        payload = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
        return _load(payload)

    def set(self, key: str, embedding: Embedding) -> None:
        try:
            self._client.set(key, _dump(embedding), ex=self._ttl_seconds)
        except RedisError:
            return

    def ping(self) -> None:
        self._client.ping()


def embed_with_cache(
    provider: EmbeddingProvider,
    cache: EmbeddingCache,
    texts: list[str],
) -> list[Embedding]:
    resolved: list[Embedding | None] = []
    missing: list[str] = []
    missing_at: list[int] = []
    for index, text in enumerate(texts):
        cached = cache.get(cache_key(provider, text))
        resolved.append(cached)
        if cached is None:
            missing.append(text)
            missing_at.append(index)
    if missing:
        fresh = provider.embed(missing)
        for index, text, embedding in zip(missing_at, missing, fresh, strict=True):
            cache.set(cache_key(provider, text), embedding)
            resolved[index] = embedding
    return [item for item in resolved if item is not None]
