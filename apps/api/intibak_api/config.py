from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "staging", "production"] = "development"
    # Presentation mode: synthetic cases and mock services only.
    demo_mode: bool = False
    database_url: str = "sqlite:///./data/intibak.db"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

    llm_provider: Literal["mock", "openai", "gemini", "local"] = "mock"
    llm_model: str = "mock-local"
    llm_model_fast: str = "mock-local"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    local_llm_base_url: str = ""
    llm_external_enabled: bool = False
    llm_legal_approved: bool = False
    llm_contract_signed: bool = False
    llm_training_disabled: bool = True
    llm_region: str = ""
    llm_timeout_seconds: float = Field(default=30.0, ge=1.0, le=120.0)
    llm_max_retries: int = Field(default=3, ge=1, le=5)
    llm_daily_cost_limit: float = Field(default=0.0, ge=0.0)
    llm_temperature: float = Field(default=0.0, ge=0.0, le=1.0)
    llm_circuit_fail_max: int = Field(default=5, ge=1, le=20)
    llm_circuit_reset_seconds: int = Field(default=60, ge=5, le=600)
    rules_path: str = ""

    auth_mode: Literal["mock", "local", "sso"] = "mock"
    auth_allowed_email_domains: str = "bartin.edu.tr,ogr.bartin.edu.tr"
    web_base_url: str = "http://localhost:3000"
    access_token_ttl_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_ttl_days: int = Field(default=7, ge=1, le=30)
    email_verify_ttl_minutes: int = Field(default=1440, ge=10)
    password_reset_ttl_minutes: int = Field(default=30, ge=5, le=60)
    mfa_challenge_ttl_minutes: int = Field(default=5, ge=1, le=15)
    cookie_secure: bool = True
    hibp_enabled: bool = True
    login_max_attempts_per_account: int = Field(default=5, ge=1)
    login_max_attempts_per_ip: int = Field(default=20, ge=1)
    login_window_seconds: int = Field(default=900, ge=60)
    captcha_provider: Literal["none", "turnstile", "hcaptcha"] = "none"
    captcha_secret_key: str = ""
    rate_limit_backend: Literal["memory", "redis"] = "memory"
    mail_backend: Literal["outbox", "smtp"] = "outbox"
    smtp_host: str = ""
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_security: Literal["starttls", "ssl"] = "starttls"
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    # Draft until Student Affairs/legal write a duration (md. 32). Empty: auto-delete off.
    # 90 days remains a written draft only; it is not an approved runtime value.
    retention_days: int | None = None
    report_copy_retention_days: int | None = None
    # Draft until BT/legal write a duration (md. 33). Empty: log purge stays off.
    security_log_retention_days: int | None = None
    real_pilot_data: bool = False
    report_signing_key: str = ""
    institutional_esign_enabled: bool = False
    storage_backend: Literal["local", "s3"] = "local"
    storage_path: str = "./uploads"
    s3_endpoint: str = "http://localhost:9000"
    s3_public_endpoint: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_bucket: str = "intibak-private"
    s3_region: str = "us-east-1"
    s3_sse_enabled: bool = True
    upload_url_ttl_seconds: int = Field(default=300, ge=60, le=900)
    incoming_object_ttl_days: int = Field(default=1, ge=1)
    quarantine_object_ttl_days: int = Field(default=30, ge=1)
    clean_object_max_age_days: int = Field(default=365, ge=1)
    upload_max_bytes: int = Field(default=20 * 1024 * 1024, ge=1024)
    upload_max_pages: int = Field(default=50, ge=1)
    upload_max_image_pixels: int = Field(default=40_000_000, ge=1_000_000)
    quota_max_files_per_user: int = Field(default=20, ge=1)
    quota_max_bytes_per_user: int = Field(default=200 * 1024 * 1024, ge=1024)

    sse_poll_interval_seconds: float = Field(default=1.0, ge=0.05, le=10.0)
    sse_max_duration_seconds: int = Field(default=300, ge=1, le=900)

    clamav_host: str = "localhost"
    clamav_port: int = Field(default=3310, ge=1, le=65535)
    clamav_timeout_seconds: int = Field(default=60, ge=1)
    worker_max_tries: int = Field(default=3, ge=1, le=10)
    worker_retry_backoff_seconds: int = Field(default=15, ge=1)
    worker_job_timeout_seconds: int = Field(default=300, ge=30)
    worker_max_jobs: int = Field(default=2, ge=1)
    worker_memory_limit_mb: int = Field(default=1536, ge=256)

    ocr_languages: str = "tur+eng"
    ocr_dpi: int = Field(default=300, ge=150, le=400)
    ocr_min_text_chars: int = Field(default=40, ge=1)
    ocr_timeout_seconds: int = Field(default=60, ge=5)
    extraction_review_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    llm_max_input_chars: int = Field(default=20_000, ge=1000)
    field_encryption_key: str = ""

    embedding_provider: Literal["mock", "bge_m3"] = "mock"
    embedding_model: str = "BAAI/bge-m3"
    # Hugging Face commit hash. Empty means "latest" and is refused in production.
    embedding_model_revision: str = "5617a9f61b028005a4858fdac845db406aefb181"
    embedding_device: str = "cpu"
    embedding_batch_size: int = Field(default=16, ge=1, le=256)
    embedding_max_length: int = Field(default=1024, ge=64, le=8192)
    embedding_cache_ttl_days: int = Field(default=30, ge=1)
    rag_collection_alias: str = "syllabus_chunks"
    rag_chunk_max_tokens: int = Field(default=400, ge=50, le=2000)
    rag_chunk_overlap_ratio: float = Field(default=0.15, ge=0.0, le=0.5)
    rag_prefetch_limit: int = Field(default=50, ge=5, le=500)
    rag_top_k: int = Field(default=5, ge=1, le=100)
    rag_index_batch_size: int = Field(default=50, ge=1)
    rag_recall_k: int = Field(default=5, ge=1, le=50)
    rag_recall_min: float = Field(default=0.80, ge=0.0, le=1.0)
    reranker_enabled: bool = False
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    reranker_model_revision: str = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
    rag_rerank_top_n: int = Field(default=20, ge=1, le=200)

    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=5, ge=0)
    slow_query_ms: int = Field(default=200, ge=1, le=10_000)

    # memory = development/tests without a worker; arq = Redis worker (staging/prod).
    job_backend: Literal["memory", "arq"] = "memory"
    queue_max_depth: int = Field(default=80, ge=1, le=10_000)
    cache_ttl_seconds: int = Field(default=60, ge=1, le=3600)
    api_rate_limit_per_ip: int = Field(default=300, ge=1)
    api_rate_limit_per_user: int = Field(default=120, ge=1)
    api_rate_window_seconds: int = Field(default=60, ge=1)
    quota_max_submits_per_user_day: int = Field(default=60, ge=1)
    # Unit prices stay 0 until a budget owner writes them (md. 37). Not an Azure invoice.
    ocr_page_cost_usd: float = Field(default=0.0, ge=0.0)
    llm_token_cost_usd: float = Field(default=0.0, ge=0.0)

    sentry_dsn: str = ""
    sentry_traces_sample_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    sentry_institutional_approved: bool = False
    otel_enabled: bool = True

    @field_validator(
        "retention_days",
        "report_copy_retention_days",
        "security_log_retention_days",
        mode="before",
    )
    @classmethod
    def _empty_optional_days(cls, value: object) -> object:
        if value == "" or value is None:
            return None
        return value

    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def allowed_email_domains(self) -> list[str]:
        return [
            domain.strip().lower()
            for domain in self.auth_allowed_email_domains.split(",")
            if domain.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
