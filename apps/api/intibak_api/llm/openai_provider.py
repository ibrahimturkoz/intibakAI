from intibak_api.llm.base import ProviderNotConfiguredError


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def complete(self, prompt: str) -> str:
        raise ProviderNotConfiguredError(
            "OpenAI provider is a stub until the approved SDK/region is wired."
        )
