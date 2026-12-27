"""Validate structured agent output and retry up to N times."""

from __future__ import annotations

from collections.abc import Callable

from pydantic import BaseModel, ValidationError


class AgentOutputError(ValueError):
    """Raised when an agent cannot produce schema-valid output."""


def validate_with_retry[T: BaseModel](
    producer: Callable[[int], object],
    model: type[T],
    *,
    max_attempts: int,
) -> T:
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        raw = producer(attempt)
        try:
            if isinstance(raw, model):
                return raw
            if isinstance(raw, str):
                return model.model_validate_json(raw)
            return model.model_validate(raw)
        except (ValidationError, ValueError) as exc:
            last_error = exc
    raise AgentOutputError(
        f"{model.__name__} failed validation after {max_attempts} attempts"
    ) from last_error
