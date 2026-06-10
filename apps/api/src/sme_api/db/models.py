"""SQLAlchemy ORM models for the CRM (PRD §9).

Design notes:
- Status/enum-like columns are stored as TEXT with app-side validation (matches
  the PRD tables) rather than DB enums, so adding a state doesn't need a migration.
- `leads` is soft-deleted via `deleted_at` (FR-CRM-3); reads filter it out.
- `messages` carries the indexes the PRD specifies. Production would PARTITION it
  by month (PRD §9.4); we keep a single table for v1 and document the intent.
- Money is NUMERIC (never float) to avoid rounding drift on quotes.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

# Embedding dimension for the KB (must match Settings.embedding_dim).
KB_EMBEDDING_DIM = 384


class User(UUIDMixin, TimestampMixin, Base):
    """Operator accounts (PRD §6.3 roles: owner/agent/viewer). Referenced by
    assigned_to / approved_by FKs. Real auth (Supabase) is out of v1 scope."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str | None] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20), default="agent", nullable=False)


class Customer(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "customers"

    phone: Mapped[str] = mapped_column(Text, unique=True, nullable=False)  # E.164
    name: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text, index=True)
    preferred_language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    preferred_area: Mapped[str | None] = mapped_column(Text)
    do_not_contact: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    conversations: Mapped[list[Conversation]] = relationship(back_populates="customer")
    leads: Mapped[list[Lead]] = relationship(back_populates="customer")


class Conversation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "conversations"

    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(String(20), nullable=False)  # web/whatsapp/twilio
    status: Mapped[str] = mapped_column(
        String(30), default="agent", nullable=False, index=True
    )  # agent/paused_for_human/closed
    first_response_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    opted_out: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)  # LLM-maintained rolling summary

    customer: Mapped[Customer] = relationship(back_populates="conversations")
    messages: Mapped[list[Message]] = relationship(back_populates="conversation")


class Message(UUIDMixin, TimestampMixin, Base):
    # NOTE: PRD §9.4 partitions this by month in production. v1 keeps it flat.
    __tablename__ = "messages"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id"), nullable=False
    )
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # inbound/outbound
    sender_role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    message_type: Mapped[str] = mapped_column(
        String(20), default="text", nullable=False
    )  # text/quote_card/system_notice
    extra: Mapped[dict | None] = mapped_column("metadata", JSONB)  # tool_call_id, quote_id refs
    trace_id: Mapped[str | None] = mapped_column(Text, index=True)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")

    __table_args__ = (Index("ix_messages_conv_created", "conversation_id", "created_at"),)


class Lead(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "leads"

    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("customers.id"), nullable=False, index=True
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id"), nullable=False, index=True
    )
    intent: Mapped[str] = mapped_column(String(20), nullable=False)
    budget_band: Mapped[str] = mapped_column(String(20), nullable=False)
    urgency: Mapped[str] = mapped_column(String(20), nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    temperature: Mapped[str] = mapped_column(String(10), default="warm", nullable=False)
    qualification_score: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), default=Decimal("0.0"), nullable=False
    )
    qualification_notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), default="open", nullable=False
    )  # open/won/lost/paused
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    customer: Mapped[Customer] = relationship(back_populates="leads")

    __table_args__ = (Index("ix_leads_status_temp", "status", "temperature"),)


class ToolCallLog(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "tool_call_logs"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id"), nullable=False
    )
    turn_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    arguments: Mapped[dict] = mapped_column(JSONB, nullable=False)
    output: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    error_message: Mapped[str | None] = mapped_column(Text)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    trace_id: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (Index("ix_toolcalls_conv_created", "conversation_id", "created_at"),)


class AgentTurnLog(UUIDMixin, TimestampMixin, Base):
    """The real per-turn LangGraph trace (PRD §5.1, §8.4, FR-DASH-4).

    One row per agent turn. ``steps`` is the ordered list of nodes that actually
    executed this turn — each with its measured duration and the facts it produced
    (classify→intent, retrieve→KB cites, plan→confidence, guard→decision,
    tool_dispatch→tool statuses). This is what makes the console's reasoning panel
    a *live* trace rather than a client-side reconstruction.
    """

    __tablename__ = "agent_turns"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id"), nullable=False
    )
    turn_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    trace_id: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str | None] = mapped_column(String(20))
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    escalated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    escalation_reason: Mapped[str | None] = mapped_column(String(40))
    total_ms: Mapped[int | None] = mapped_column(Integer)
    steps: Mapped[list] = mapped_column(JSONB, nullable=False)

    __table_args__ = (Index("ix_agent_turns_conv_created", "conversation_id", "created_at"),)


class Quote(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "quotes"

    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id"))
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), index=True)
    lead_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("leads.id"))
    line_items: Mapped[list] = mapped_column(JSONB, nullable=False)
    subtotal_aed: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0"))
    discount_aed: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"))
    total_aed: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    approval_reason: Mapped[str | None] = mapped_column(Text)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (Index("ix_quotes_status_valid", "status", "valid_until"),)


class FollowUp(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "followups"

    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id"), nullable=False, index=True)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id"), nullable=False
    )
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)
    template_id: Mapped[str] = mapped_column(String(80), nullable=False)
    template_vars: Mapped[dict | None] = mapped_column(JSONB)
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="scheduled", nullable=False)
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (Index("ix_followups_status_sched", "status", "scheduled_at"),)


class EscalationEvent(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "escalation_events"

    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id"), index=True)
    reason_code: Mapped[str] = mapped_column(String(40), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_action: Mapped[str | None] = mapped_column(Text)
    urgency: Mapped[str] = mapped_column(String(10), nullable=False, default="normal")
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (Index("ix_escalations_status_urgency", "status", "urgency", "created_at"),)


class KbChunk(UUIDMixin, TimestampMixin, Base):
    """A chunk of the policy/pricing knowledge base with its embedding (PRD §6.4,
    §5.5.5). Retrieval grounds the agent's answers so it never invents prices."""

    __tablename__ = "kb_chunks"

    namespace: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )  # pricing/policy/faq/inventory
    source: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(KB_EMBEDDING_DIM), nullable=False)
    extra: Mapped[dict | None] = mapped_column("metadata", JSONB)

    # HNSW index for fast cosine search. Declared here so metadata matches the DB
    # (otherwise Alembic autogenerate keeps trying to drop it).
    __table_args__ = (
        Index(
            "ix_kb_chunks_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )


class EvalRun(UUIDMixin, TimestampMixin, Base):
    """A persisted evaluation run (PRD §11, FR-DASH-5) — metrics over the eval set
    for a given prompt/model, so the dashboard can chart quality over time."""

    __tablename__ = "eval_runs"

    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    model: Mapped[str | None] = mapped_column(String(80))
    num_cases: Mapped[int] = mapped_column(Integer, nullable=False)
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    git_sha: Mapped[str | None] = mapped_column(String(40))


class AuditLog(UUIDMixin, TimestampMixin, Base):
    """Append-only audit trail (PRD FR-CRM-4): every write to Lead/Quote/Customer
    records actor, table, row, and a before/after diff — written in the same
    transaction as the change, not async."""

    __tablename__ = "audit_logs"

    table_name: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    row_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)  # insert/update/soft_delete
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False)  # agent/human/system
    actor_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True))
    diff: Mapped[dict] = mapped_column(JSONB, nullable=False)
