from typing import Protocol


class ProviderNotConfiguredError(RuntimeError):
    """Raised when a non-mock LLM backend is selected before integration."""


class ExternalModelDisabledError(RuntimeError):
    """Raised when a hosted model is requested without legal/contract enablement."""


class LLMProvider(Protocol):
    name: str

    def complete(self, prompt: str) -> str:
        """Return a model completion for an already-redacted prompt."""
