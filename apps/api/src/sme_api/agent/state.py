"""The agent turn state (PRD §5.1 — explicit, inspectable state per transition)."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from sme_schemas import AgentTurn

from ..tools.dispatch import DispatchResult


class AgentState(TypedDict, total=False):
    # ── inputs / context (set by ingest) ──
    conversation_id: str
    customer_id: str | None
    customer_phone: str
    lead_id: str | None
    lead_exists: bool
    known: dict[str, Any]
    history: list[dict[str, str]]  # [{role, content}]
    kb_chunks: list[dict]  # grounding snippets retrieved before planning
    inbound_text: str
    trace_id: str
    turn_id: str

    # ── per-node trace (real LangGraph trace, persisted to agent_turns) ──
    # operator.add reducer: each node appends its own step, so a replan loop
    # honestly records two `plan` steps rather than overwriting.
    trace_steps: Annotated[list[dict], operator.add]

    # ── working state ──
    turn: AgentTurn | None
    intent: str
    confidence: float
    escalate: bool
    escalation_reason: str | None
    guard_summary: str | None
    tool_results: list[DispatchResult]
    schema_errors: list[str]
    retries: int
    replan: bool

    # ── outputs ──
    early_exit: bool
    escalated: bool
    opted_out: bool
    final_reply: str | None
    final_message_type: str
