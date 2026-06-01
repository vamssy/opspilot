"""Quote repository — totals computed server-side, never trusted from the LLM."""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Quote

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
