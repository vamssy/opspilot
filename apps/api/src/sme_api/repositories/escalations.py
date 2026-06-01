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
