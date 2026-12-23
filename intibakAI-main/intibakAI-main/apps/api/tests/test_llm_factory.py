import pytest
from intibak_api.config import Settings
from intibak_api.llm.base import ProviderNotConfiguredError
from intibak_api.llm.factory import create_llm_provider
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.llm.pii_redactor import PIIRedactor
from intibak_api.llm.redacting import RedactingLLMProvider

VALID_TCKN = "10000000146"


def test_factory_defaults_to_redacting_mock() -> None:
    provider = create_llm_provider(Settings(llm_provider="mock"))
    assert provider.name == "mock"
    assert provider.complete("Merhaba") == "MOCK_COMPLETION"


@pytest.mark.parametrize("name", ["openai", "gemini", "local"])
def test_factory_builds_stub_providers(name: str) -> None:
    provider = create_llm_provider(Settings(llm_provider=name))  # type: ignore[arg-type]
    assert provider.name == name
    with pytest.raises(ProviderNotConfiguredError):
        provider.complete("ders icerigi")


def test_redacting_wrapper_strips_pii_before_inner_call() -> None:
    inner = MockLLMProvider()
    provider = RedactingLLMProvider(inner, PIIRedactor())
    provider.complete(f"TCKN {VALID_TCKN} ders Fizik I")
    assert inner.last_prompt is not None
    assert VALID_TCKN not in inner.last_prompt
    assert "Fizik I" in inner.last_prompt
