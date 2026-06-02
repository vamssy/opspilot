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
    # Comma-separated allowed origins for the dashboard/chat frontend (CORS).
    # In prod set this to your Vercel URL, e.g. https://sme-agent.vercel.app
    cors_origins: str = "http://localhost:3000"
    # Seed demo data + KB on startup if the DB is empty (handy for a fresh deploy).
    seed_on_start: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # LLM provider selection. "mock" needs no API key and runs the whole system
    # end-to-end — the default so the project is runnable out of the box.
    #   mock       — deterministic, no key
    #   anthropic  — Claude (anthropic_api_key)
    #   groq/gemini/openai — OpenAI-compatible adapter (llm_api_key), preset base_url+model
    llm_provider: Literal["mock", "anthropic", "groq", "gemini", "openai"] = "mock"

    # Anthropic provider
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # OpenAI-compatible providers (groq/gemini/openai). base_url + model default
    # from a preset per provider; override here only if you need to.
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""

    # Embeddings for the policy/pricing knowledge base (Sprint 5 RAG).
    #   hash      — deterministic, zero-dependency, deploy-light (default)
    #   fastembed — real ONNX semantic embeddings (pip install -e '.[fastembed]')
    embedding_provider: Literal["hash", "fastembed"] = "hash"
    embedding_dim: int = 384  # fixed so the pgvector column is provider-stable
    embedding_model: str = "BAAI/bge-small-en-v1.5"  # fastembed only (also 384-dim)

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
