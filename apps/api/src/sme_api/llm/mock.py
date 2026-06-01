"""Deterministic mock LLM — the default provider (PRD: runnable with no API key).

The mock returns plausible, schema-valid output so the entire system (agent loop,
tool dispatch, dashboard, traces) runs end-to-end in dev and CI without spending
tokens. It uses light keyword heuristics so demos feel coherent, but it is NOT a
real model — swap to the Anthropic provider for genuine reasoning.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sme_schemas import AgentTurn

from .base import LLMClient, LLMMessage, LLMUsage


def _approx_tokens(text: str) -> int:
    # Rough 4-chars-per-token heuristic; good enough for mock cost accounting.
    return max(1, len(text) // 4)


class MockLLMClient(LLMClient):
    name = "mock"

    async def generate_structured(self, *, system, messages, response_model):
        usage = LLMUsage(
            input_tokens=_approx_tokens(system) + sum(_approx_tokens(m.content) for m in messages),
            output_tokens=40,
        )

        if response_model is AgentTurn:
            return self._mock_agent_turn(messages), usage  # type: ignore[return-value]

        # Fallback: try to build the model from defaults. Real structured shapes
        # are exercised via AgentTurn; other models get a best-effort empty build.
        try:
            return response_model(), usage  # type: ignore[call-arg]
        except Exception as exc:  # pragma: no cover - defensive
            raise NotImplementedError(
                f"MockLLMClient has no canned response for {response_model.__name__}"
            ) from exc

    async def generate_text(self, *, system, messages):
        last = messages[-1].content if messages else ""
        usage = LLMUsage(input_tokens=_approx_tokens(last), output_tokens=12)
        return ("Thanks for your message — a team member will follow up shortly.", usage)

    def _mock_agent_turn(self, messages: list[LLMMessage]) -> AgentTurn:
        last = (messages[-1].content if messages else "").lower()

        if any(w in last for w in ("stop", "unsubscribe", "opt out", "opt-out")):
            intent, reply = "opt_out", "You've been unsubscribed. We won't message you again."
        elif any(w in last for w in ("complaint", "refund", "angry", "terrible")):
            intent, reply = "complaint", "I'm sorry to hear that — let me get a colleague to help."
        elif any(w in last for w in ("book", "viewing", "appointment", "schedule")):
            intent, reply = "booking", "Happy to help you book — could I take your name and number?"
        else:
            intent, reply = (
                "enquiry",
                "Thanks for reaching out! Could you share your budget and preferred area?",
            )

        return AgentTurn(
            conversation_id=self._conversation_id(messages),
            intent=intent,  # type: ignore[arg-type]
            confidence=0.9,
            tool_calls=[],
            customer_reply=reply,
            escalate=intent == "complaint",
            escalation_reason="complaint" if intent == "complaint" else None,
            qualification_state={"name": "missing", "budget_band": "missing"},
            generated_at=datetime.now(timezone.utc),
        )

    @staticmethod
    def _conversation_id(messages: list[LLMMessage]) -> UUID:
        # The orchestrator overrides this with the real conversation id; the mock
        # just needs a valid UUID to satisfy the schema in isolation.
        return uuid4()
