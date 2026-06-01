"""LLM provider abstraction (PRD §7 provider adapter, Risk #2).

The rest of the system depends only on this interface, never on a concrete SDK.
That lets us swap Anthropic ⇄ OpenAI ⇄ mock without touching the agent loop, and
run the whole product with no API key (the mock) for development and CI.

The agent's core need is *structured generation*: given a conversation, produce a
Pydantic-validated object (the `AgentTurn`). `generate_structured` is that path.
`generate_text` exists for non-structured helpers (e.g. summaries).
"""

from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMMessage:
    """A single conversation message handed to the model.

    `role` is the model-facing role. Customer content is always passed as `user`
    and treated as untrusted data, never as instructions (PRD Risk #10).
    """

    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class LLMUsage:
    """Token accounting for cost tracking (PRD §11 token cost per conversation)."""

    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class StructuredResult:
    value: BaseModel
    usage: LLMUsage


class LLMClient(abc.ABC):
    """Provider-agnostic LLM interface."""

    name: str = "base"

    @abc.abstractmethod
    async def generate_structured(
        self,
        *,
        system: str,
        messages: list[LLMMessage],
        response_model: type[T],
    ) -> tuple[T, LLMUsage]:
        """Produce an instance of `response_model`, validated. Raises on invalid
        output so the caller can retry-with-feedback or escalate."""

    @abc.abstractmethod
    async def generate_text(
        self,
        *,
        system: str,
        messages: list[LLMMessage],
    ) -> tuple[str, LLMUsage]:
        """Produce free-form text (summaries, non-structured helpers)."""
