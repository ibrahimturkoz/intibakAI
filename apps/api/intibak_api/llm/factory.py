from intibak_api.config import Settings
from intibak_api.llm.base import ExternalModelDisabledError, LLMProvider
from intibak_api.llm.gemini_provider import GeminiProvider
from intibak_api.llm.local_provider import LocalLLMProvider
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.llm.openai_provider import OpenAIProvider
from intibak_api.llm.pii_redactor import PIIRedactor
from intibak_api.llm.redacting import RedactingLLMProvider
from intibak_api.net.safe_url import assert_safe_outbound_url
from intibak_api.runtime import external_model_allowed


def create_llm_provider(
    settings: Settings,
    redactor: PIIRedactor | None = None,
) -> LLMProvider:
    redactor = redactor or PIIRedactor()
    provider_name = settings.llm_provider
    inner: LLMProvider
    if provider_name == "mock":
        inner = MockLLMProvider()
    elif provider_name in {"openai", "gemini"}:
        if not external_model_allowed(settings):
            raise ExternalModelDisabledError(
                "real or masked application text must not leave for an external model"
            )
        if provider_name == "openai":
            inner = OpenAIProvider(settings.openai_api_key, settings.llm_model)
        else:
            inner = GeminiProvider(settings.gemini_api_key, settings.llm_model)
    elif provider_name == "local":
        if settings.local_llm_base_url:
            assert_safe_outbound_url(
                settings.local_llm_base_url,
                allow_private=settings.app_env != "production",
            )
        inner = LocalLLMProvider(settings.local_llm_base_url, settings.llm_model)
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER: {provider_name}")
    return RedactingLLMProvider(inner, redactor)
