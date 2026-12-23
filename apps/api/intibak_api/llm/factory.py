from intibak_api.config import Settings
from intibak_api.llm.base import LLMProvider
from intibak_api.llm.gemini_provider import GeminiProvider
from intibak_api.llm.local_provider import LocalLLMProvider
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.llm.openai_provider import OpenAIProvider
from intibak_api.llm.pii_redactor import PIIRedactor
from intibak_api.llm.redacting import RedactingLLMProvider


def create_llm_provider(
    settings: Settings,
    redactor: PIIRedactor | None = None,
) -> LLMProvider:
    redactor = redactor or PIIRedactor()
    provider_name = settings.llm_provider
    inner: LLMProvider
    if provider_name == "mock":
        inner = MockLLMProvider()
    elif provider_name == "openai":
        inner = OpenAIProvider(settings.openai_api_key, settings.llm_model)
    elif provider_name == "gemini":
        inner = GeminiProvider(settings.gemini_api_key, settings.llm_model)
    elif provider_name == "local":
        inner = LocalLLMProvider(settings.local_llm_base_url, settings.llm_model)
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER: {provider_name}")
    return RedactingLLMProvider(inner, redactor)
