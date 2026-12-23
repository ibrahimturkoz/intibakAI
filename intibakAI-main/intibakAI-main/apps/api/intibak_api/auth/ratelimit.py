import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock
from typing import Protocol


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
