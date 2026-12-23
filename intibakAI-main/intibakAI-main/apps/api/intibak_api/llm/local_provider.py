from intibak_api.llm.base import ProviderNotConfiguredError


class LocalLLMProvider:
    name = "local"

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url
        self.model = model

    def complete(self, prompt: str) -> str:
        raise ProviderNotConfiguredError(
            "Local LLM provider is a stub until the on-prem endpoint is wired."
        )
