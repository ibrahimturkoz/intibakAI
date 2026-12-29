"""Runtime gates for real data, external models, and error tracking."""

from intibak_api.config import Settings

_EXTERNAL_PROVIDERS = frozenset({"openai", "gemini"})
_ALLOWED_LLM_REGIONS = frozenset({"tr", "eu", "ab"})


class RuntimeGateError(ValueError):
    """Raised when a closed legal/IT gate would be bypassed."""


def external_model_allowed(settings: Settings) -> bool:
    if settings.llm_provider not in _EXTERNAL_PROVIDERS:
        return True
    region = settings.llm_region.strip().lower()
    return (
        settings.llm_external_enabled
        and settings.llm_legal_approved
        and settings.llm_contract_signed
        and settings.llm_training_disabled
        and region in _ALLOWED_LLM_REGIONS
        and settings.llm_daily_cost_limit > 0
    )


def assert_runtime_gates(settings: Settings) -> None:
    if settings.demo_mode and (
        settings.app_env != "development"
        or settings.real_pilot_data
        or settings.auth_mode != "mock"
        or settings.llm_provider != "mock"
        or settings.embedding_provider != "mock"
        or settings.job_backend != "memory"
        or settings.storage_backend != "local"
        or settings.mail_backend != "outbox"
        or settings.sentry_dsn
        or settings.otel_enabled
        or settings.llm_external_enabled
        or settings.rate_limit_backend != "memory"
        or settings.institutional_esign_enabled
        or not settings.database_url.startswith("sqlite:///")
        or not settings.database_url.endswith("/demo.db")
    ):
        raise RuntimeGateError(
            "DEMO_MODE requires development, mock services and a dedicated demo.db"
        )
    if settings.real_pilot_data and settings.app_env != "production":
        raise RuntimeGateError(
            "REAL_PILOT_DATA is allowed only when APP_ENV=production on the BARU host"
        )
    if settings.app_env == "development" and settings.real_pilot_data:
        raise RuntimeGateError("Real or anonymous pilot data must not enter development")
    if settings.llm_provider in _EXTERNAL_PROVIDERS and not external_model_allowed(settings):
        raise RuntimeGateError(
            "External models stay closed until legal approval, contract, "
            "no-training, TR/AB region and a daily cost limit are all set"
        )
    if settings.sentry_dsn and not settings.sentry_institutional_approved:
        raise RuntimeGateError("SENTRY_DSN stays unused until BT accepts an external error tracker")
    if settings.app_env in {"staging", "production"}:
        if settings.retention_days is not None and settings.retention_days < 1:
            raise RuntimeGateError("RETENTION_DAYS must stay empty until an approved duration")
        if settings.storage_backend == "s3" and (
            not settings.s3_access_key or not settings.s3_secret_key
        ):
            raise RuntimeGateError("S3 service-account keys are required outside development")
