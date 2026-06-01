"""Provider-adapter wiring tests (no network)."""

import pytest

from sme_api.llm.openai_compatible import OpenAICompatibleLLMClient


def test_groq_preset_resolves():
    c = OpenAICompatibleLLMClient(provider="groq", api_key="dummy")
    assert c.name == "groq"
    assert "groq.com" in c._base_url
    assert c._model == "llama-3.3-70b-versatile"


def test_gemini_preset_resolves():
    c = OpenAICompatibleLLMClient(provider="gemini", api_key="dummy")
    assert "generativelanguage" in c._base_url
    assert c._model == "gemini-2.0-flash"


def test_model_override_wins():
    c = OpenAICompatibleLLMClient(provider="groq", api_key="dummy", model="custom-model")
    assert c._model == "custom-model"


def test_missing_key_raises():
    with pytest.raises(RuntimeError):
        OpenAICompatibleLLMClient(provider="groq", api_key="")
