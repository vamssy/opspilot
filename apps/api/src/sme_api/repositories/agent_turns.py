"""Agent-turn trace repository — persists the real per-node LangGraph trace.

One ``agent_turns`` row per turn, written in the same transaction as the turn's
tool effects + outbound message. This is the source of truth the console reads
to render a *live* reasoning trace (not a client-side reconstruction)."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import AgentTurnLog


async def record(
    session: AsyncSession,
    *,
    conversation_id: uuid.UUID,
    turn_id: uuid.UUID,
    trace_id: str,
    intent: str | None,
    confidence: float | None,
    escalated: bool,
    escalation_reason: str | None,
    steps: list[dict],
) -> AgentTurnLog:
    row = AgentTurnLog(
        conversation_id=conversation_id,
        turn_id=turn_id,
        trace_id=trace_id,
        intent=intent,
        confidence=Decimal(str(round(confidence, 2))) if confidence is not None else None,
        escalated=escalated,
        escalation_reason=escalation_reason,
        total_ms=sum(int(s.get("ms") or 0) for s in steps),
        steps=steps,
    )
    session.add(row)
    return row


async def latest_for_conversation(
    session: AsyncSession, conversation_id: uuid.UUID
) -> AgentTurnLog | None:
    """The most recent turn — i.e. the one that produced the inbox item."""
    res = await session.execute(
        select(AgentTurnLog)
        .where(AgentTurnLog.conversation_id == conversation_id)
        .order_by(desc(AgentTurnLog.created_at))
        .limit(1)
    )
    return res.scalars().first()
