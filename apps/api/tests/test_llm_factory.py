import pytest
from intibak_api.config import Settings
from intibak_api.llm.base import ExternalModelDisabledError, ProviderNotConfiguredError
from intibak_api.llm.factory import create_llm_provider
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.llm.pii_redactor import PIIRedactor
from intibak_api.llm.redacting import RedactingLLMProvider

VALID_TCKN = "10000000146"


def test_factory_defaults_to_redacting_mock() -> None:
    provider = create_llm_provider(Settings(llm_provider="mock"))
    assert provider.name == "mock"
    assert provider.complete("Merhaba") == "MOCK_COMPLETION"


def test_factory_builds_local_stub() -> None:
    provider = create_llm_provider(Settings(llm_provider="local"))
    assert provider.name == "local"
    with pytest.raises(ProviderNotConfiguredError):
        provider.complete("ders icerigi")


@pytest.mark.parametrize("name", ["openai", "gemini"])
def test_factory_refuses_external_providers_until_contract(name: str) -> None:
    with pytest.raises(ExternalModelDisabledError):
        create_llm_provider(Settings(llm_provider=name))  # type: ignore[arg-type]


@pytest.mark.parametrize("name", ["openai", "gemini"])
def test_factory_builds_external_stubs_after_all_gates(name: str) -> None:
    provider = create_llm_provider(
        Settings(
            llm_provider=name,  # type: ignore[arg-type]
            llm_external_enabled=True,
            llm_legal_approved=True,
            llm_contract_signed=True,
            llm_training_disabled=True,
            llm_region="eu",
            llm_daily_cost_limit=1.0,
        )
    )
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
