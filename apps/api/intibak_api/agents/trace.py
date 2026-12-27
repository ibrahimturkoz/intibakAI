"""Masked trace of agent runs: inputs, outputs, prompt version, rule version."""

from __future__ import annotations

from typing import Any

from intibak_api.llm.pii_redactor import PIIRedactor


def mask_trace(payload: dict[str, Any], redactor: PIIRedactor | None = None) -> dict[str, Any]:
    scrubber = redactor or PIIRedactor()
    return {
        "input": scrubber.sanitize_for_llm(payload.get("input", {})),
        "output": payload.get("output", {}),
        "prompt_version": payload.get("prompt_version"),
        "rule_version": payload.get("rule_version"),
        "model_name": payload.get("model_name"),
    }
