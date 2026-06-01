"""Lead repository — soft delete (FR-CRM-3) + audited patches (FR-CRM-4)."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Lead
from .audit import diff_dict, record_audit

# Fields a PATCH may touch.
_PATCHABLE = {"temperature", "status", "assigned_to", "qualification_notes"}


async def find_recent_for_customer(
    session: AsyncSession, customer_id: uuid.UUID, *, within_days: int = 30
) -> Lead | None:
    """Most recent non-deleted lead for a customer within `within_days`.

    Powers create_lead's dedup rule (PRD §5.5.1: duplicate phone in last 30 days
    returns the existing lead with status='already_exists')."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=within_days)
    res = await session.execute(
        select(Lead)
        .where(
            and_(
                Lead.customer_id == customer_id,
                Lead.deleted_at.is_(None),
                Lead.created_at >= cutoff,
            )
        )
        .order_by(Lead.created_at.desc())
        .limit(1)
    )
    return res.scalar_one_or_none()


async def create(
    session: AsyncSession,
    *,
    customer_id: uuid.UUID,
    conversation_id: uuid.UUID,
    intent: str,
    budget_band: str,
    urgency: str,
    source: str,
    temperature: str = "warm",
    qualification_score: Decimal | float = 0.0,
    qualification_notes: str | None = None,
    actor_type: str = "agent",
) -> Lead:
    lead = Lead(
        customer_id=customer_id,
        conversation_id=conversation_id,
        intent=intent,
        budget_band=budget_band,
        urgency=urgency,
        source=source,
        temperature=temperature,
        qualification_score=Decimal(str(qualification_score)),
        qualification_notes=qualification_notes,
        status="open",
    )
    session.add(lead)
    await session.flush()
    await record_audit(
        session,
        table_name="leads",
        row_id=lead.id,
        action="insert",
        diff={"intent": intent, "budget_band": budget_band, "temperature": temperature},
        actor_type=actor_type,
    )
    await session.flush()
    return lead


async def get(session: AsyncSession, lead_id: uuid.UUID) -> Lead | None:
    """Fetch a lead, honouring soft-delete (FR-CRM-3 — reads filter deleted_at)."""
    lead = await session.get(Lead, lead_id)
    if lead is None or lead.deleted_at is not None:
        return None
    return lead


async def get_by_conversation(session: AsyncSession, conversation_id: uuid.UUID) -> Lead | None:
    res = await session.execute(
        select(Lead).where(and_(Lead.conversation_id == conversation_id, Lead.deleted_at.is_(None)))
    )
    return res.scalars().first()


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
