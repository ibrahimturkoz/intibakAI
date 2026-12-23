from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    database_url: str = "sqlite:///./data/intibak.db"

    llm_provider: Literal["mock", "openai", "gemini", "local"] = "mock"
    llm_model: str = "mock-local"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    local_llm_base_url: str = ""

    auth_mode: Literal["mock", "sso"] = "mock"

    retention_days: int = Field(default=90, ge=1)
    storage_path: str = "./uploads"


@lru_cache
def get_settings() -> Settings:
    return Settings()
