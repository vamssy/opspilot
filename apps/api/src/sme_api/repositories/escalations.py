"""Escalation repository — the handoff_to_human sink + dashboard queue."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import EscalationEvent


async def create(
    session: AsyncSession,
    *,
    conversation_id: uuid.UUID,
    reason_code: str,
    summary: str,
    suggested_action: str | None = None,
    urgency: str = "normal",
) -> tuple[EscalationEvent, int]:
    """Create an escalation and return it with its queue position (number of
    open escalations ahead of it)."""
    esc = EscalationEvent(
        conversation_id=conversation_id,
        reason_code=reason_code,
        summary=summary,
        suggested_action=suggested_action,
        urgency=urgency,
        status="open",
    )
    session.add(esc)
    await session.flush()
    position = await session.scalar(
        select(func.count()).select_from(EscalationEvent).where(EscalationEvent.status == "open")
    )
    return esc, int(position or 1)


async def list_open(session: AsyncSession, *, limit: int = 50) -> list[EscalationEvent]:
    res = await session.execute(
        select(EscalationEvent)
        .where(EscalationEvent.status == "open")
        .order_by(EscalationEvent.created_at.desc())
        .limit(limit)
    )
    return list(res.scalars().all())


async def get(session: AsyncSession, escalation_id: uuid.UUID) -> EscalationEvent | None:
    return await session.get(EscalationEvent, escalation_id)


async def acknowledge(
    session: AsyncSession, esc: EscalationEvent, *, actor_id: uuid.UUID | None = None
) -> EscalationEvent:
    esc.status = "acknowledged"
    esc.assigned_to = actor_id
    await session.flush()
    return esc


async def resolve(
    session: AsyncSession,
    esc: EscalationEvent,
    *,
    resolution_notes: str | None,
    return_to_agent: bool,
) -> EscalationEvent:
    from datetime import datetime, timezone

    esc.status = "returned_to_agent" if return_to_agent else "resolved"
    esc.resolution_notes = resolution_notes
    esc.resolved_at = datetime.now(timezone.utc)
    await session.flush()
    return esc


async def resolve_open_for_conversation(
    session: AsyncSession, conversation_id: uuid.UUID, *, reason_code: str | None = None
) -> int:
    """Resolve open escalations for a conversation (e.g. when a quote they were
    gating gets approved). Returns the count resolved."""
    from datetime import datetime, timezone

    stmt = select(EscalationEvent).where(
        EscalationEvent.conversation_id == conversation_id,
        EscalationEvent.status.in_(("open", "acknowledged")),
    )
    if reason_code:
        stmt = stmt.where(EscalationEvent.reason_code == reason_code)
    rows = list((await session.execute(stmt)).scalars().all())
    for e in rows:
        e.status = "resolved"
        e.resolved_at = datetime.now(timezone.utc)
    await session.flush()
    return len(rows)
