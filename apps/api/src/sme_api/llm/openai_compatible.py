"""OpenAI-compatible LLM provider — one adapter for Groq, Gemini, and OpenAI.

All three expose the OpenAI Chat Completions API, so a single client (the official
`openai` SDK with a configurable `base_url`) covers them. Structured output is
forced via a single function tool whose parameters are the target Pydantic model's
JSON schema (`tool_choice` pins it) — the same hard-validation guarantee the mock
and Anthropic providers give.

Default home is Groq's free tier (Llama 3.3 70B): fast, no credit card, real
tool-calling — ideal for a portfolio demo.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from .base import LLMClient, LLMMessage, LLMUsage


def _loosen_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Strip `enum`/`format` constraints from a JSON schema.

    Some providers (notably Groq) validate the tool schema server-side and reject
    the WHOLE call with an opaque 400 if any single value is off-enum — we never
    see the output to repair it. We instead send a permissive schema, keep the
    allowed values in the prompt as guidance, and enforce them ourselves with
    Pydantic (turning a dead-end 400 into a clean retry-with-feedback)."""
    s = copy.deepcopy(schema)

    def strip(node: Any) -> None:
        if isinstance(node, dict):
            node.pop("enum", None)
            node.pop("format", None)
            for v in node.values():
                strip(v)
        elif isinstance(node, list):
            for v in node:
                strip(v)

    strip(s)
    return s

# provider -> (base_url, default_model)
PRESETS: dict[str, tuple[str, str]] = {
    "groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-2.0-flash"),
    "openai": ("https://api.openai.com/v1", "gpt-4o-mini"),
}


class OpenAICompatibleLLMClient(LLMClient):
    def __init__(
        self,
        *,
        provider: str,
        api_key: str,
        base_url: str = "",
        model: str = "",
    ) -> None:
        self.name = provider
        preset = PRESETS.get(provider, PRESETS["openai"])
        self._base_url = base_url or preset[0]
        self._model = model or preset[1]
        if not api_key:
            raise RuntimeError(
                f"LLM_PROVIDER={provider} but LLM_API_KEY is empty. "
                "Set it in .env (free Groq key at console.groq.com) or use LLM_PROVIDER=mock."
            )
        try:
            from openai import AsyncOpenAI
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("openai SDK not installed. Run: pip install -e ./apps/api") from exc
        self._client = AsyncOpenAI(api_key=api_key, base_url=self._base_url)

    @staticmethod
    def _to_openai(system: str, messages: list[LLMMessage]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = [{"role": "system", "content": system}]
        for m in messages:
            if m.role in ("user", "assistant"):
                out.append({"role": m.role, "content": m.content})
        return out

    async def generate_structured(self, *, system, messages, response_model):
        tool = {
            "type": "function",
            "function": {
                "name": "emit",
                "description": f"Emit a valid {response_model.__name__} object.",
                "parameters": _loosen_schema(response_model.model_json_schema()),
            },
        }
        resp = await self._client.chat.completions.create(
            model=self._model,
            messages=self._to_openai(system, messages),
            tools=[tool],
            tool_choice={"type": "function", "function": {"name": "emit"}},
            temperature=0.2,
        )
        choice = resp.choices[0].message
        if not choice.tool_calls:
            raise ValueError("model did not return a tool call for structured output")
        args = json.loads(choice.tool_calls[0].function.arguments)
        usage = self._usage(resp)
        # Pydantic validates; invalid output raises here for retry-with-feedback.
        return response_model.model_validate(args), usage

    async def generate_text(self, *, system, messages):
        resp = await self._client.chat.completions.create(
            model=self._model,
            messages=self._to_openai(system, messages),
            temperature=0.3,
        )
        return (resp.choices[0].message.content or ""), self._usage(resp)

    @staticmethod
    def _usage(resp) -> LLMUsage:
        u = getattr(resp, "usage", None)
        if u is None:
            return LLMUsage()
        return LLMUsage(
            input_tokens=getattr(u, "prompt_tokens", 0) or 0,
            output_tokens=getattr(u, "completion_tokens", 0) or 0,
        )
