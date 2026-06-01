"""Anthropic Claude provider (PRD §7 — primary provider, Sonnet tier).

Structured output is obtained via Claude's tool-use mode: we expose a single tool
whose `input_schema` is the target Pydantic model's JSON schema and force the
model to call it (`tool_choice`). The tool input is then validated by Pydantic —
the same hard-validation guarantee the mock and the agent loop rely on.

This path is wired but exercised only when LLM_PROVIDER=anthropic and a key is
present; the project runs fully on the mock until then.
"""

from __future__ import annotations

from typing import Any

from .base import LLMClient, LLMMessage, LLMUsage


class AnthropicLLMClient(LLMClient):
    name = "anthropic"

    def __init__(self, *, api_key: str, model: str) -> None:
        if not api_key:
            raise RuntimeError(
                "LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is empty. "
                "Set it in .env or switch LLM_PROVIDER=mock."
            )
        try:
            from anthropic import AsyncAnthropic
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "anthropic SDK not installed. Run: pip install -e '.[anthropic]'"
            ) from exc

        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    @staticmethod
    def _split(messages: list[LLMMessage]) -> list[dict[str, Any]]:
        # Anthropic takes system separately; only user/assistant turns go here.
        return [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in ("user", "assistant")
        ]

    async def generate_structured(self, *, system, messages, response_model):
        schema = response_model.model_json_schema()
        tool = {
            "name": "emit",
            "description": f"Emit a valid {response_model.__name__} object.",
            "input_schema": schema,
        }
        resp = await self._client.messages.create(
            model=self._model,
            max_tokens=2048,
            system=system,
            messages=self._split(messages),
            tools=[tool],
            tool_choice={"type": "tool", "name": "emit"},
        )
        tool_use = next(b for b in resp.content if b.type == "tool_use")
        usage = LLMUsage(
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
        )
        # Pydantic validates; invalid output raises here for retry-with-feedback.
        return response_model.model_validate(tool_use.input), usage

    async def generate_text(self, *, system, messages):
        resp = await self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            system=system,
            messages=self._split(messages),
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        usage = LLMUsage(
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
        )
        return text, usage
