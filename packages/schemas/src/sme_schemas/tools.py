"""Typed input/output schemas for the six agent tools (PRD §5.5).

These are the contract between the LLM and the orchestrator. The LLM never
performs a side effect directly — it emits a `ToolInvocation` whose `arguments`
must validate against one of the *Input models below. Validation failures are
caught here, fed back to the model, and retried (PRD §4.4 FR-TOOL-3).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from .enums import (
    BudgetBand,
    HandoffReason,
    LeadIntent,
    LeadSource,
    Temperature,
    Urgency,
)

# ── create_lead (PRD §5.5.1) ──────────────────────────────────────────────────


class CreateLeadInput(BaseModel):
    """Create a new qualified lead in the CRM."""

    conversation_id: UUID
    customer_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(pattern=r"^\+?[0-9]{8,15}$")
    email: EmailStr | None = None
    intent: LeadIntent
    budget_band: BudgetBand
    urgency: Urgency
    source: LeadSource
    notes: str = Field(default="", max_length=2000)
    temperature: Temperature = "warm"

    @field_validator("phone")
    @classmethod
    def normalise_phone(cls, v: str) -> str:
        v = re.sub(r"[^\d+]", "", v)
        if not v.startswith("+"):
            v = "+971" + v.lstrip("0")  # default to UAE country code
        return v


class CreateLeadOutput(BaseModel):
    lead_id: UUID
    status: str  # "created" | "already_exists"
    qualification_score: float


# ── update_customer (PRD §5.5.2) ──────────────────────────────────────────────

# Only these fields may be patched by the agent. Everything else (phone, id,
# created_at, ...) is off-limits and rejected at the schema layer.
_CUSTOMER_WRITABLE = {
    "name",
    "email",
    "preferred_language",
    "preferred_area",
    "notes",
    "do_not_contact",
}


class UpdateCustomerInput(BaseModel):
    """Update whitelisted fields on an existing customer record."""

    customer_id: UUID
    fields: dict = Field(description="Partial dict of fields to update")

    @field_validator("fields")
    @classmethod
    def whitelist(cls, v: dict) -> dict:
        bad = set(v.keys()) - _CUSTOMER_WRITABLE
        if bad:
            raise ValueError(f"Field(s) not allowed for agent update: {sorted(bad)}")
        return v


class UpdateCustomerOutput(BaseModel):
    customer_id: UUID
    updated_fields: list[str]


# ── draft_quote (PRD §5.5.3) ──────────────────────────────────────────────────


class QuoteLineItem(BaseModel):
    sku: str = Field(min_length=1, max_length=50)
    description: str = Field(min_length=1, max_length=300)
    unit_price_aed: Decimal = Field(gt=0, decimal_places=2)
    quantity: int = Field(ge=1, le=999)


class DraftQuoteInput(BaseModel):
    """Draft a quotation. Always enters as status='draft'."""

    conversation_id: UUID
    customer_id: UUID
    line_items: list[QuoteLineItem] = Field(min_length=1, max_length=20)
    discount_pct: float = Field(default=0.0, ge=0.0, le=30.0)
    validity_days: int = Field(default=7, ge=1, le=60)
    notes: str = Field(default="", max_length=1000)

    @field_validator("discount_pct")
    @classmethod
    def discount_policy(cls, v: float) -> float:
        # Hard ceiling at 30%. The 5% "requires approval" threshold is a *policy*
        # decision applied by the guard layer, not a schema rejection.
        if v > 30.0:
            raise ValueError("Discount cannot exceed 30%")
        return v


class DraftQuoteOutput(BaseModel):
    quote_id: UUID
    status: str  # "draft" | "pending_approval"
    subtotal_aed: Decimal
    discount_aed: Decimal
    total_aed: Decimal
    requires_approval: bool
    approval_reason: str | None = None


# ── schedule_followup (PRD §5.5.4) ────────────────────────────────────────────


class ScheduleFollowupInput(BaseModel):
    """Schedule a follow-up touch for a lead."""

    lead_id: UUID
    scheduled_at: datetime
    channel: str  # "whatsapp" | "email"
    template_id: str = Field(min_length=1, max_length=80)
    template_vars: dict = Field(default_factory=dict)
    reason: str = Field(min_length=5, max_length=300)

    @field_validator("scheduled_at")
    @classmethod
    def future_only(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        if v <= datetime.now(timezone.utc):
            raise ValueError("scheduled_at must be in the future")
        return v

    @field_validator("channel")
    @classmethod
    def valid_channel(cls, v: str) -> str:
        if v not in {"whatsapp", "email"}:
            raise ValueError("channel must be 'whatsapp' or 'email'")
        return v


class ScheduleFollowupOutput(BaseModel):
    followup_id: UUID
    scheduled_at: datetime
    status: str  # "scheduled" | "shifted_to_next_window"


# ── search_policy (PRD §5.5.5) ────────────────────────────────────────────────


class SearchPolicyInput(BaseModel):
    """RAG retrieval over the policy/pricing knowledge base."""

    query: str = Field(min_length=3, max_length=500)
    namespace: str = "policy"  # "pricing" | "policy" | "faq" | "inventory"
    top_k: int = Field(default=4, ge=1, le=10)

    @field_validator("namespace")
    @classmethod
    def valid_namespace(cls, v: str) -> str:
        if v not in {"pricing", "policy", "faq", "inventory"}:
            raise ValueError("namespace must be one of pricing|policy|faq|inventory")
        return v


class PolicyChunk(BaseModel):
    chunk_id: str
    text: str
    source: str
    score: float


class SearchPolicyOutput(BaseModel):
    chunks: list[PolicyChunk]
    no_results: bool


# ── handoff_to_human (PRD §5.5.6) ─────────────────────────────────────────────


class HandoffToHumanInput(BaseModel):
    """Escalate the conversation to a human operator. The escape hatch — never
    itself requires approval."""

    conversation_id: UUID
    reason_code: HandoffReason
    summary: str = Field(min_length=20, max_length=2000)
    suggested_action: str | None = Field(default=None, max_length=500)
    urgency: str = "normal"  # "low" | "normal" | "high"


class HandoffToHumanOutput(BaseModel):
    escalation_id: UUID
    queued_at: datetime
    queue_position: int
