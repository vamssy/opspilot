"""The fully-typed output of one agent reasoning step (PRD §5.4).

Every agent turn is constrained to produce an `AgentTurn`. The LLM does not emit
free text with side effects — it emits this object via the provider's structured
output mode. Any deviation is a hard validation error (retried once, then
escalated), which is what makes the system replayable and evaluable.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from .enums import Intent, ToolName


class ToolInvocation(BaseModel):
    """A single tool the agent wants to execute this turn."""

    tool_name: ToolName
    arguments: dict
    rationale: str = Field(min_length=10, max_length=500)


class ProposedTurn(BaseModel):
    """The LLM-facing slice of an agent turn — the *semantic plan* only.

    Deliberately excludes system-owned fields (`conversation_id`, `generated_at`):
    the model should never fabricate identifiers (some providers, e.g. Groq,
    server-validate the tool schema and hard-fail on a bad `uuid`), and the
    orchestrator owns those values anyway. `AgentTurn.from_proposed` wraps this
    into the full, persisted turn.
    """

    intent: Intent
    confidence: float = Field(ge=0.0, le=1.0)
    tool_calls: list[ToolInvocation] = Field(default_factory=list, max_length=10)
    customer_reply: str | None = Field(default=None, max_length=1500)
    escalate: bool = False
    escalation_reason: str | None = None
    qualification_state: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def reason_required_when_escalating(self) -> ProposedTurn:
        if self.escalate and not self.escalation_reason:
            raise ValueError("escalation_reason required when escalate=True")
        return self


class AgentTurn(BaseModel):
    """The structured output of one agent reasoning step."""

    conversation_id: UUID
    intent: Intent
    confidence: float = Field(ge=0.0, le=1.0)
    tool_calls: list[ToolInvocation] = Field(default_factory=list, max_length=10)
    customer_reply: str | None = Field(default=None, max_length=1500)
    escalate: bool = False
    escalation_reason: str | None = None
    qualification_state: dict = Field(default_factory=dict)
    generated_at: datetime

    @model_validator(mode="after")
    def reason_required_when_escalating(self) -> AgentTurn:
        # A model validator (not a field validator) so the check runs even when
        # escalation_reason is left at its default — Pydantic v2 skips field
        # validators on unset defaults, which would silently let escalate=True
        # through with no reason.
        if self.escalate and not self.escalation_reason:
            raise ValueError("escalation_reason required when escalate=True")
        return self

    @classmethod
    def from_proposed(
        cls, proposed: ProposedTurn, *, conversation_id: UUID, generated_at: datetime
    ) -> AgentTurn:
        return cls(
            conversation_id=conversation_id,
            generated_at=generated_at,
            **proposed.model_dump(),
        )
