"""Lead repository — soft delete (FR-CRM-3) + audited patches (FR-CRM-4)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Lead
from .audit import diff_dict, record_audit

# Fields a PATCH may touch.
_PATCHABLE = {"temperature", "status", "assigned_to", "qualification_notes"}


async def get(session: AsyncSession, lead_id: uuid.UUID) -> Lead | None:
    """Fetch a lead, honouring soft-delete (FR-CRM-3 — reads filter deleted_at)."""
    lead = await session.get(Lead, lead_id)
    if lead is None or lead.deleted_at is not None:
        return None
    return lead


async def list_leads(
    session: AsyncSession,
    *,
    status: str | None = None,
    temperature: str | None = None,
    assigned_to: uuid.UUID | None = None,
    limit: int = 50,
) -> list[Lead]:
    stmt = select(Lead).where(Lead.deleted_at.is_(None))  # default filter
    if status:
        stmt = stmt.where(Lead.status == status)
    if temperature:
        stmt = stmt.where(Lead.temperature == temperature)
    if assigned_to:
        stmt = stmt.where(Lead.assigned_to == assigned_to)
    stmt = stmt.order_by(Lead.created_at.desc()).limit(limit)
    res = await session.execute(stmt)
    return list(res.scalars().all())


async def patch(
    session: AsyncSession,
    lead: Lead,
    changes: dict[str, Any],
    *,
    actor_type: str = "human",
    actor_id: uuid.UUID | None = None,
) -> Lead:
    bad = set(changes) - _PATCHABLE
    if bad:
        raise ValueError(f"Fields not patchable: {sorted(bad)}")

    before = {k: getattr(lead, k) for k in changes}
    for k, v in changes.items():
        setattr(lead, k, v)
    after = {k: getattr(lead, k) for k in changes}

    d = diff_dict(before, after)
    if d:
        await record_audit(
            session,
            table_name="leads",
            row_id=lead.id,
            action="update",
            diff=d,
            actor_type=actor_type,
            actor_id=actor_id,
        )
    await session.flush()
    return lead


async def soft_delete(
    session: AsyncSession,
    lead: Lead,
    *,
    actor_type: str = "human",
    actor_id: uuid.UUID | None = None,
) -> None:
    lead.deleted_at = datetime.now(timezone.utc)
    await record_audit(
        session,
        table_name="leads",
        row_id=lead.id,
        action="soft_delete",
        diff={"deleted_at": {"from": None, "to": str(lead.deleted_at)}},
        actor_type=actor_type,
        actor_id=actor_id,
    )
    await session.flush()
