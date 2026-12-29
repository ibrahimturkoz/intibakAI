"""Redis cache for catalog and rules. Falls back to process memory if Redis is down."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Protocol

from redis import Redis
from redis.exceptions import RedisError

from intibak_api.config import Settings


class ResponseCache(Protocol):
    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str, ttl_seconds: int) -> None: ...


class MemoryResponseCache:
    def __init__(self) -> None:
        self._data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        _ = ttl_seconds
        self._data[key] = value


class RedisResponseCache:
    def __init__(self, redis_url: str) -> None:
        self._client = Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=0.2,
            socket_timeout=0.2,
        )

    def ping(self) -> None:
        self._client.ping()

    def get(self, key: str) -> str | None:
        try:
            value = self._client.get(key)
        except RedisError:
            return None
        return value if isinstance(value, str) else None

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        try:
            self._client.set(key, value, ex=ttl_seconds)
        except RedisError:
            return


def create_response_cache(settings: Settings) -> ResponseCache:
    try:
        cache = RedisResponseCache(settings.redis_url)
        cache.ping()
        return cache
    except Exception:
        return MemoryResponseCache()


def etag_for(payload: str) -> str:
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f'"{digest}"'


def dumps(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=True, sort_keys=True, default=str)
