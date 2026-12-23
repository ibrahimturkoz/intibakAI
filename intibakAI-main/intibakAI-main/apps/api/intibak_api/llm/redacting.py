from intibak_api.llm.base import LLMProvider
from intibak_api.llm.pii_redactor import PIIRedactor


class RedactingLLMProvider:
    """Ensures every outbound prompt is scrubbed before the inner provider."""

    def __init__(self, inner: LLMProvider, redactor: PIIRedactor) -> None:
        self._inner = inner
        self._redactor = redactor
        self.name = inner.name

    def complete(self, prompt: str) -> str:
        return self._inner.complete(self._redactor.redact_text(prompt))

    def complete_payload(self, payload: object) -> str:
        sanitized = self._redactor.sanitize_for_llm(payload)
        return self.complete(str(sanitized))
