"""Follow-up repository (full scheduler/dispatch lands in Sprint 4)."""

from __future__ import annotations

import uuid
from datetime import datetime, time, timedelta, timezone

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
