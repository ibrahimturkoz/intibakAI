import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock
from typing import Protocol
from uuid import uuid4

import redis

from intibak_api.config import Settings


class RateLimiter(Protocol):
    def is_blocked(self, key: str, limit: int, window_seconds: int) -> bool: ...

    def record(self, key: str) -> None: ...

    def hit(self, key: str, limit: int, window_seconds: int) -> bool: ...

    def reset(self, key: str) -> None: ...


class InMemoryRateLimiter:
    """Sliding-window counter. Single-process only; multi-worker deploys need Redis."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, window_seconds: int) -> deque[float]:
        events = self._events[key]
        cutoff = self._clock() - window_seconds
        while events and events[0] <= cutoff:
            events.popleft()
        return events

    def is_blocked(self, key: str, limit: int, window_seconds: int) -> bool:
        with self._lock:
            return len(self._prune(key, window_seconds)) >= limit

    def record(self, key: str) -> None:
        with self._lock:
            self._events[key].append(self._clock())

    def hit(self, key: str, limit: int, window_seconds: int) -> bool:
        with self._lock:
            events = self._prune(key, window_seconds)
            if len(events) >= limit:
                return False
            events.append(self._clock())
            return True

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)


_HIT_SCRIPT = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
if redis.call('ZCARD', key) >= limit then
  return 0
end
redis.call('ZADD', key, now, ARGV[4])
redis.call('EXPIRE', key, window)
return 1
"""


class RedisRateLimiter:
    """Sliding-window counter shared across workers. Uses wall-clock time: hosts must be in sync."""

    def __init__(
        self,
        client: redis.Redis,
        *,
        max_window_seconds: int,
        prefix: str = "intibak:ratelimit:",
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._client = client
        self._max_window = max_window_seconds
        self._prefix = prefix
        self._clock = clock
        self._hit = client.register_script(_HIT_SCRIPT)

    def _key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def is_blocked(self, key: str, limit: int, window_seconds: int) -> bool:
        name = self._key(key)
        pipe = self._client.pipeline()
        pipe.zremrangebyscore(name, "-inf", self._clock() - window_seconds)
        pipe.zcard(name)
        _, count = pipe.execute()
        return int(count) >= limit

    def record(self, key: str) -> None:
        name = self._key(key)
        now = self._clock()
        pipe = self._client.pipeline()
        pipe.zadd(name, {f"{now}:{uuid4().hex}": now})
        pipe.expire(name, self._max_window)
        pipe.execute()

    def hit(self, key: str, limit: int, window_seconds: int) -> bool:
        now = self._clock()
        allowed = self._hit(
            keys=[self._key(key)],
            args=[now, window_seconds, limit, f"{now}:{uuid4().hex}"],
        )
        return int(allowed) == 1

    def reset(self, key: str) -> None:
        self._client.delete(self._key(key))


def create_rate_limiter(settings: Settings) -> RateLimiter:
    if settings.rate_limit_backend == "memory":
        return InMemoryRateLimiter()
    return RedisRateLimiter(
        redis.Redis.from_url(settings.redis_url),
        max_window_seconds=max(settings.login_window_seconds, settings.api_rate_window_seconds),
    )
