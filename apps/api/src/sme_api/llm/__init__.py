"""LLM provider factory — resolves the configured provider into a client."""

from __future__ import annotations

from functools import lru_cache

from ..config import get_settings
from .base import LLMClient, LLMMessage, LLMUsage
from .mock import MockLLMClient

__all__ = ["LLMClient", "LLMMessage", "LLMUsage", "get_llm_client"]


@lru_cache
def get_llm_client() -> LLMClient:
    settings = get_settings()
    if settings.llm_provider == "anthropic":
        from .anthropic_client import AnthropicLLMClient

        return AnthropicLLMClient(
            api_key=settings.anthropic_api_key,
            model=settings.anthropic_model,
        )
    return MockLLMClient()
