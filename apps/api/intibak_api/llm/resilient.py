"""Timeouts, retries, circuit breaker, and mock fallback for the job path."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from intibak_api.config import Settings
from intibak_api.llm.base import LLMProvider
from intibak_api.llm.mock import MockLLMProvider

logger = logging.getLogger("intibak_api.llm")


class ResilientLLMProvider:
    def __init__(
        self,
        inner: LLMProvider,
        settings: Settings,
        *,
        fallback: LLMProvider | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._inner = inner
        self._settings = settings
        self._fallback = fallback or MockLLMProvider()
        self._clock = clock
        self._failures = 0
        self._opened_at = 0.0
        self.name = inner.name
        self.used_fallback = False
        self.last_prompt_chars = 0

    def complete(self, prompt: str) -> str:
        self.last_prompt_chars = len(prompt)
        self.used_fallback = False
        if self._circuit_open():
            return self._fallback_complete(prompt, "circuit_open")
        last_error: Exception | None = None
        for attempt in range(self._settings.llm_max_retries):
            try:
                result = self._inner.complete(prompt)
                self._failures = 0
                return result
            except Exception as exc:  # noqa: BLE001  # provider errors stay inside the worker
                last_error = exc
                self._failures += 1
                logger.warning("llm_retry attempt=%s error=%s", attempt + 1, type(exc).__name__)
                if self._failures >= self._settings.llm_circuit_fail_max:
                    self._opened_at = self._clock()
                    break
        return self._fallback_complete(prompt, type(last_error).__name__ if last_error else "error")

    def _circuit_open(self) -> bool:
        if self._failures < self._settings.llm_circuit_fail_max:
            return False
        elapsed = self._clock() - self._opened_at
        if elapsed >= self._settings.llm_circuit_reset_seconds:
            self._failures = 0
            return False
        return True

    def _fallback_complete(self, prompt: str, reason: str) -> str:
        logger.warning("llm_fallback reason=%s", reason)
        self.used_fallback = True
        self.name = self._fallback.name
        return self._fallback.complete(prompt)
