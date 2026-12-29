"""Timeout, retry with jitter, circuit breaker, daily cost cap, external-model gate."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from intibak_api.config import Settings
from intibak_api.llm.base import ExternalModelDisabledError, LLMProvider
from intibak_api.runtime import external_model_allowed

__all__ = [
    "AgentTimeoutError",
    "CircuitOpenError",
    "CostLimitExceededError",
    "ExternalModelDisabledError",
    "ModelGuard",
    "run_with_timeout",
]


class CostLimitExceededError(RuntimeError):
    """Raised when the daily model cost cap would be exceeded."""


class CircuitOpenError(RuntimeError):
    """Raised when the model circuit is open."""


class AgentTimeoutError(TimeoutError):
    """Raised when an agent call exceeds the configured timeout."""


@dataclass
class CircuitBreaker:
    fail_max: int
    reset_seconds: int
    failures: int = 0
    opened_at: float | None = None

    def before_call(self) -> None:
        if self.opened_at is None:
            return
        if time.monotonic() - self.opened_at >= self.reset_seconds:
            self.opened_at = None
            self.failures = 0
            return
        raise CircuitOpenError("model circuit is open")

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.fail_max:
            self.opened_at = time.monotonic()


@dataclass
class CostLedger:
    daily_limit: float
    spent: float = 0.0

    def charge(self, amount: float) -> None:
        if self.daily_limit <= 0 and amount > 0:
            raise CostLimitExceededError("daily external model cost limit is 0")
        if self.spent + amount > self.daily_limit:
            raise CostLimitExceededError("daily model cost limit exceeded")
        self.spent += amount


@dataclass
class ModelGuard:
    settings: Settings
    breaker: CircuitBreaker = field(init=False)
    ledger: CostLedger = field(init=False)

    def __post_init__(self) -> None:
        self.breaker = CircuitBreaker(
            fail_max=self.settings.llm_circuit_fail_max,
            reset_seconds=self.settings.llm_circuit_reset_seconds,
        )
        self.ledger = CostLedger(daily_limit=self.settings.llm_daily_cost_limit)

    def assert_provider_allowed(self) -> None:
        if not external_model_allowed(self.settings):
            raise ExternalModelDisabledError(
                "external models stay closed until legal review and contract are in place"
            )

    def model_for(self, tier: str) -> str:
        if tier == "fast":
            return self.settings.llm_model_fast
        return self.settings.llm_model

    def complete(self, provider: LLMProvider, prompt: str, *, cost: float = 0.0) -> str:
        self.assert_provider_allowed()
        self.breaker.before_call()
        last_error: Exception | None = None
        for attempt in range(1, self.settings.llm_max_retries + 1):
            started = time.monotonic()
            try:
                self.ledger.charge(cost)
                result = provider.complete(prompt)
                elapsed = time.monotonic() - started
                if elapsed > self.settings.llm_timeout_seconds:
                    raise AgentTimeoutError("agent call exceeded timeout")
                self.breaker.record_success()
                return result
            except (CostLimitExceededError, ExternalModelDisabledError, CircuitOpenError):
                raise
            except Exception as exc:  # noqa: BLE001  # retry then surface
                last_error = exc
                self.breaker.record_failure()
                if attempt >= self.settings.llm_max_retries:
                    break
                jitter = random.Random(attempt).uniform(0, 0.05)
                time.sleep(jitter)
        raise AgentTimeoutError("agent call failed after retries") from last_error


def run_with_timeout(fn: Callable[[], str], timeout_seconds: float) -> str:
    started = time.monotonic()
    result = fn()
    if time.monotonic() - started > timeout_seconds:
        raise AgentTimeoutError("agent call exceeded timeout")
    return result
