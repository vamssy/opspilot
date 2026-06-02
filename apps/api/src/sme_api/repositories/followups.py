"""Follow-up repository (full scheduler/dispatch lands in Sprint 4)."""

from __future__ import annotations

import uuid
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import FollowUp

# Do-not-disturb window in GST (UTC+4): 21:00–08:00 (PRD §5.5.4, FR-FU-4).
DND_START = time(21, 0)
DND_END = time(8, 0)
_GST = timezone(timedelta(hours=4))


def shift_out_of_dnd(scheduled_at: datetime) -> tuple[datetime, bool]:
    """If the time falls in the GST DND window, shift to the next 08:00 GST."""
    local = scheduled_at.astimezone(_GST)
    t = local.time()
    in_dnd = t >= DND_START or t < DND_END
    if not in_dnd:
        return scheduled_at, False
    # Next 08:00 GST (today if before 08:00, else tomorrow).
    next_day = local.date() if t < DND_END else (local.date() + timedelta(days=1))
    shifted_local = datetime.combine(next_day, DND_END, tzinfo=_GST)
    return shifted_local.astimezone(timezone.utc), True


async def create(
    session: AsyncSession,
    *,
    lead_id: uuid.UUID,
    conversation_id: uuid.UUID,
    scheduled_at: datetime,
    channel: str,
    template_id: str,
    template_vars: dict,
    reason: str,
) -> tuple[FollowUp, bool]:
    shifted_at, shifted = shift_out_of_dnd(scheduled_at)
    fu = FollowUp(
        lead_id=lead_id,
        conversation_id=conversation_id,
        scheduled_at=shifted_at,
        channel=channel,
        template_id=template_id,
        template_vars=template_vars,
        reason=reason,
        status="scheduled",
    )
    session.add(fu)
    await session.flush()
    return fu, shifted


async def get(session: AsyncSession, followup_id: uuid.UUID) -> FollowUp | None:
    return await session.get(FollowUp, followup_id)


async def list_followups(
    session: AsyncSession, *, status: str | None = "scheduled", limit: int = 50
) -> list[FollowUp]:
    stmt = select(FollowUp)
    if status:
        stmt = stmt.where(FollowUp.status == status)
    stmt = stmt.order_by(FollowUp.scheduled_at.asc()).limit(limit)
    res = await session.execute(stmt)
    return list(res.scalars().all())


async def due_now(session: AsyncSession, *, limit: int = 50) -> list[FollowUp]:
    """Scheduled follow-ups whose time has arrived (scheduler picks these up)."""
    now = datetime.now(timezone.utc)
    res = await session.execute(
        select(FollowUp)
        .where(FollowUp.status == "scheduled", FollowUp.scheduled_at <= now)
        .order_by(FollowUp.scheduled_at.asc())
        .limit(limit)
    )
    return list(res.scalars().all())


async def mark_dispatched(session: AsyncSession, fu: FollowUp) -> None:
    fu.status = "dispatched"
    fu.dispatched_at = datetime.now(timezone.utc)
    await session.flush()


async def mark_cancelled(session: AsyncSession, fu: FollowUp) -> None:
    fu.status = "cancelled"
    await session.flush()


async def supersede_open_for_conversation(
    session: AsyncSession, conversation_id: uuid.UUID
) -> int:
    """When a customer replies, pending follow-ups are no longer needed
    (FR-FU-2). Returns the count superseded."""
    rows = list(
        (
            await session.execute(
                select(FollowUp).where(
                    FollowUp.conversation_id == conversation_id,
                    FollowUp.status == "scheduled",
                )
            )
        )
        .scalars()
        .all()
    )
    for fu in rows:
        fu.status = "superseded"
    await session.flush()
    return len(rows)
