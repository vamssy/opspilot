"""Quote repository — totals computed server-side, never trusted from the LLM."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Quote
from .audit import record_audit

# Policy thresholds (PRD §5.5.3): above either, the quote needs human approval.
DISCOUNT_APPROVAL_PCT = Decimal("5")
TOTAL_APPROVAL_AED = Decimal("50000")


def compute_totals(
    line_items: list[dict], discount_pct: Decimal | float
) -> tuple[Decimal, Decimal, Decimal]:
    subtotal = sum(
        (Decimal(str(li["unit_price_aed"])) * int(li["quantity"]) for li in line_items),
        Decimal("0"),
    )
    discount = (subtotal * Decimal(str(discount_pct)) / Decimal("100")).quantize(Decimal("0.01"))
    total = (subtotal - discount).quantize(Decimal("0.01"))
    return subtotal.quantize(Decimal("0.01")), discount, total


def approval_decision(total: Decimal, discount_pct: Decimal | float) -> tuple[bool, str | None]:
    if Decimal(str(discount_pct)) > DISCOUNT_APPROVAL_PCT:
        return True, "discount_exceeds_policy"
    if total > TOTAL_APPROVAL_AED:
        return True, "total_exceeds_threshold"
    return False, None


async def create(
    session: AsyncSession,
    *,
    conversation_id: uuid.UUID,
    customer_id: uuid.UUID,
    lead_id: uuid.UUID | None,
    line_items: list[dict],
    discount_pct: Decimal | float,
    validity_days: int,
) -> Quote:
    subtotal, discount_aed, total = compute_totals(line_items, discount_pct)
    requires_approval, reason = approval_decision(total, discount_pct)
    quote = Quote(
        conversation_id=conversation_id,
        customer_id=customer_id,
        lead_id=lead_id,
        line_items=line_items,
        subtotal_aed=subtotal,
        discount_pct=Decimal(str(discount_pct)),
        discount_aed=discount_aed,
        total_aed=total,
        status="pending_approval" if requires_approval else "draft",
        approval_reason=reason,
        valid_until=date.today() + timedelta(days=validity_days),
    )
    session.add(quote)
    await session.flush()
    return quote


async def get(session: AsyncSession, quote_id: uuid.UUID) -> Quote | None:
    return await session.get(Quote, quote_id)


async def list_quotes(
    session: AsyncSession, *, status: str | None = None, limit: int = 50
) -> list[Quote]:
    stmt = select(Quote)
    if status:
        stmt = stmt.where(Quote.status == status)
    stmt = stmt.order_by(Quote.created_at.desc()).limit(limit)
    res = await session.execute(stmt)
    return list(res.scalars().all())


# Allowed status transitions (PRD §9.6 / §4.5).
_TRANSITIONS = {
    "draft": {"pending_approval", "approved", "rejected"},
    "pending_approval": {"approved", "rejected"},
    "approved": {"sent", "rejected"},
    "sent": {"accepted", "rejected", "expired"},
}


async def _transition(
    session: AsyncSession,
    quote: Quote,
    to_status: str,
    *,
    actor_id: uuid.UUID | None,
    extra: dict | None = None,
) -> Quote:
    if to_status not in _TRANSITIONS.get(quote.status, set()):
        raise ValueError(f"cannot move quote from {quote.status} to {to_status}")
    before = quote.status
    quote.status = to_status
    for k, v in (extra or {}).items():
        setattr(quote, k, v)
    await record_audit(
        session,
        table_name="quotes",
        row_id=quote.id,
        action="update",
        diff={"status": {"from": before, "to": to_status}},
        actor_type="human",
        actor_id=actor_id,
    )
    await session.flush()
    return quote


async def approve(session: AsyncSession, quote: Quote, *, actor_id: uuid.UUID | None) -> Quote:
    return await _transition(
        session, quote, "approved", actor_id=actor_id, extra={"approved_by": actor_id}
    )


async def reject(session: AsyncSession, quote: Quote, *, actor_id: uuid.UUID | None) -> Quote:
    return await _transition(session, quote, "rejected", actor_id=actor_id)


async def mark_sent(session: AsyncSession, quote: Quote, *, actor_id: uuid.UUID | None) -> Quote:
    return await _transition(
        session, quote, "sent", actor_id=actor_id,
        extra={"sent_at": datetime.now(timezone.utc)},
    )
