"""API request/response DTOs.

Separate from the tool schemas in `packages/schemas` (those are the LLM↔tool
contract) and from the ORM models (persistence). These shape the HTTP boundary.
`from_attributes=True` lets us build them directly from ORM rows.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class _ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ── Customers ─────────────────────────────────────────────────────────────────


class CustomerRead(_ORM):
    id: UUID
    phone: str
    name: str | None
    email: str | None
    preferred_language: str
    preferred_area: str | None
    do_not_contact: bool
    created_at: datetime


# ── Conversations / messages ──────────────────────────────────────────────────


class MessageRead(_ORM):
    id: UUID
    direction: str
    sender_role: str
    content: str
    message_type: str
    trace_id: str | None
    created_at: datetime


class ConversationRead(_ORM):
    id: UUID
    customer_id: UUID
    channel: str
    status: str
    opted_out: bool
    first_response_at: datetime | None
    last_message_at: datetime | None
    summary: str | None
    created_at: datetime


class ConversationDetail(ConversationRead):
    messages: list[MessageRead] = Field(default_factory=list)


class CreateConversationRequest(BaseModel):
    customer_phone: str
    channel: str = "web"
    initial_message: str | None = None


# ── Leads ─────────────────────────────────────────────────────────────────────


class LeadRead(_ORM):
    id: UUID
    customer_id: UUID
    conversation_id: UUID
    intent: str
    budget_band: str
    urgency: str
    source: str
    temperature: str
    qualification_score: Decimal
    qualification_notes: str | None
    status: str
    assigned_to: UUID | None
    created_at: datetime


class PatchLeadRequest(BaseModel):
    temperature: str | None = None
    status: str | None = None
    assigned_to: UUID | None = None
    qualification_notes: str | None = None


# ── Tool calls (replay/audit) ─────────────────────────────────────────────────


class ToolCallRead(_ORM):
    id: UUID
    turn_id: UUID
    tool_name: str
    arguments: dict
    output: dict | None
    status: str
    error_message: str | None
    duration_ms: int | None
    requires_approval: bool
    trace_id: str
    created_at: datetime


# ── Quotes ────────────────────────────────────────────────────────────────────


class QuoteRead(_ORM):
    id: UUID
    conversation_id: UUID
    customer_id: UUID
    lead_id: UUID | None
    line_items: list
    subtotal_aed: Decimal
    discount_pct: Decimal
    discount_aed: Decimal
    total_aed: Decimal
    status: str
    valid_until: date
    approval_reason: str | None
    sent_at: datetime | None
    created_at: datetime


# ── Follow-ups ────────────────────────────────────────────────────────────────


class FollowUpRead(_ORM):
    id: UUID
    lead_id: UUID
    conversation_id: UUID
    scheduled_at: datetime
    channel: str
    template_id: str
    reason: str | None
    status: str
    dispatched_at: datetime | None
    created_at: datetime


# ── Escalations ───────────────────────────────────────────────────────────────


class EscalationRead(_ORM):
    id: UUID
    conversation_id: UUID
    reason_code: str
    summary: str
    suggested_action: str | None
    urgency: str
    status: str
    created_at: datetime


# ── Metrics ───────────────────────────────────────────────────────────────────


class EvalRunRead(_ORM):
    id: UUID
    provider: str
    model: str | None
    num_cases: int
    metrics: dict
    passed: bool
    git_sha: str | None
    created_at: datetime


class TodayMetrics(BaseModel):
    leads_created: int
    hot_leads: int
    pending_approvals: int
    avg_first_response_seconds: float | None
    open_escalations: int
    tool_call_success_rate_24h: float | None
    conversations_total: int
    autonomy_rate: float | None = None


# ── Errors ────────────────────────────────────────────────────────────────────


class ErrorBody(BaseModel):
    code: str
    message: str
    trace_id: str | None = None


def error(code: str, message: str, trace_id: str | None = None) -> dict:
    return {"error": ErrorBody(code=code, message=message, trace_id=trace_id).model_dump()}
