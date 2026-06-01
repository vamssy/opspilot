"""Typed application settings, loaded from environment / .env (PRD §6.3).

Using pydantic-settings keeps configuration validated and typed — the same
discipline we apply to tool calls applies to config. Read settings via
`get_settings()` so they're parsed once and cached.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_env: Literal["local", "staging", "prod"] = "local"
    log_level: str = "INFO"

    # LLM provider selection. "mock" needs no API key and runs the whole system
    # end-to-end — the default so the project is runnable out of the box.
    llm_provider: Literal["mock", "anthropic"] = "mock"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # Datastores
    database_url: str = "postgresql+asyncpg://sme:sme@localhost:5432/sme"
    redis_url: str = "redis://localhost:6379/0"

    # Observability (optional — tracing is a no-op until both keys are present)
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    @property
    def langfuse_enabled(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
