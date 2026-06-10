"""Operator Console API — server-side joins for the approval inbox, the live
conversation list, and the per-conversation detail bundle.

These endpoints exist so the console frontend can render rich cards in one round
trip instead of fanning out across customers/leads/quotes/messages.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..db.models import (
    Conversation,
    Customer,
    EscalationEvent,
    Lead,
    Message,
    Quote,
    ToolCallLog,
)
from ..repositories import agent_turns as turn_repo

router = APIRouter(prefix="/api/v1/console", tags=["console"])


def _hm(dt) -> str:
    return dt.strftime("%H:%M") if dt else ""


def _lead_dict(lead: Lead | None) -> dict | None:
    if lead is None:
        return None
    return {
        "intent": lead.intent,
        "budget_band": lead.budget_band,
        "urgency": lead.urgency,
        "temperature": lead.temperature,
        "score": float(lead.qualification_score),
    }


def _quote_dict(q: Quote) -> dict:
    line_items = [
        {
            "label": li.get("description", li.get("sku", "Item")),
            "amount": float(Decimal(str(li["unit_price_aed"])) * int(li.get("quantity", 1))),
        }
        for li in q.line_items
    ]
    title = q.line_items[0].get("description") if q.line_items else "Quotation"
    valid_days = max((q.valid_until - date.today()).days, 0) if q.valid_until else 7
    return {
        "title": title,
        "line_items": line_items,
        "discount_pct": float(q.discount_pct),
        "valid_days": valid_days or 7,
        "status": q.status,
    }


async def _lead_for(session: AsyncSession, conversation_id: UUID) -> Lead | None:
    res = await session.execute(
        select(Lead).where(Lead.conversation_id == conversation_id, Lead.deleted_at.is_(None))
    )
    return res.scalars().first()


def _trace_steps(turn) -> dict | None:
    """Shape the persisted per-node trace for the console reasoning panel.

    Returns None when no real trace exists (e.g. a conversation seeded before this
    feature) so the frontend can fall back to its labelled reconstruction."""
    if turn is None or not turn.steps:
        return None
    steps = [
        {
            "node": s.get("node"),
            "label": s.get("label"),
            "ms": s.get("ms"),
            "status": s.get("status"),
            "detail": s.get("detail"),
            "blocked": s.get("status") == "blocked",
            "cites": (s.get("meta") or {}).get("cites") or [],
        }
        for s in turn.steps
    ]
    return {
        "steps": steps,
        "total_ms": turn.total_ms,
        "intent": turn.intent,
        "confidence": float(turn.confidence) if turn.confidence is not None else None,
        "escalated": turn.escalated,
    }


async def _trace_for(session: AsyncSession, conversation_id: UUID) -> str | None:
    return await session.scalar(
        select(ToolCallLog.trace_id)
        .where(ToolCallLog.conversation_id == conversation_id)
        .order_by(desc(ToolCallLog.created_at))
        .limit(1)
    )


@router.get("/inbox")
async def inbox(session: AsyncSession = Depends(get_session)) -> list[dict]:
    items: list[dict] = []

    # Pending-approval quotes.
    quotes = (
        (
            await session.execute(
                select(Quote)
                .where(Quote.status == "pending_approval")
                .order_by(desc(Quote.created_at))
            )
        )
        .scalars()
        .all()
    )
    for q in quotes:
        customer = await session.get(Customer, q.customer_id)
        lead = await _lead_for(session, q.conversation_id)
        disc = float(q.discount_pct)
        is_contract = disc == 0
        items.append(
            {
                "id": str(q.id),
                "conversation_id": str(q.conversation_id),
                "kind": "quote",
                "reasonCode": "contract_send" if is_contract else "discount_over_threshold",
                "reason": (
                    "Tenancy contract send requires approval"
                    if is_contract
                    else f"Discount {disc:.0f}% exceeds 5% agent limit"
                ),
                "urgency": "high" if disc >= 10 else "medium",
                "customer": _customer_dict(customer),
                "receivedAt": q.created_at.isoformat(),
                "lead": _lead_dict(lead),
                "quote": _quote_dict(q),
                "summary": (
                    f"The agent drafted a quote with a {disc:.0f}% discount, above the 5% "
                    "autonomous limit, so it is held for your approval."
                    if not is_contract
                    else "The customer accepted the quote. Sending a tenancy contract is a "
                    "high-stakes action that always routes to a human."
                ),
                "trace_id": await _trace_for(session, q.conversation_id),
            }
        )

    # Open escalations.
    escs = (
        (
            await session.execute(
                select(EscalationEvent)
                .where(EscalationEvent.status == "open")
                .order_by(desc(EscalationEvent.created_at))
            )
        )
        .scalars()
        .all()
    )
    for e in escs:
        # A discount-approval escalation is already represented by its pending
        # quote in the inbox — don't show it twice.
        if e.reason_code == "discount_exceeds_policy":
            continue
        conv = await session.get(Conversation, e.conversation_id)
        customer = await session.get(Customer, conv.customer_id) if conv else None
        lead = await _lead_for(session, e.conversation_id)
        items.append(
            {
                "id": str(e.id),
                "conversation_id": str(e.conversation_id),
                "kind": "escalation",
                "reasonCode": e.reason_code,
                "reason": e.reason_code.replace("_", " ").capitalize(),
                "urgency": e.urgency,
                "customer": _customer_dict(customer),
                "receivedAt": e.created_at.isoformat(),
                "lead": _lead_dict(lead),
                "summary": e.summary,
                "suggested_action": e.suggested_action,
                "trace_id": await _trace_for(session, e.conversation_id),
            }
        )

    items.sort(key=lambda i: i["receivedAt"], reverse=True)
    return items


def _customer_dict(c: Customer | None) -> dict:
    if c is None:
        return {"name": "Unknown", "phone": "", "area": ""}
    return {"name": c.name or "Unknown", "phone": c.phone, "area": c.preferred_area or ""}


@router.get("/live")
async def live(session: AsyncSession = Depends(get_session)) -> list[dict]:
    convs = (
        (
            await session.execute(
                select(Conversation).order_by(desc(Conversation.last_message_at)).limit(12)
            )
        )
        .scalars()
        .all()
    )
    out = []
    for conv in convs:
        customer = await session.get(Customer, conv.customer_id)
        last_msg = await session.scalar(
            select(Message.content)
            .where(Message.conversation_id == conv.id)
            .order_by(desc(Message.created_at))
            .limit(1)
        )
        lead = await _lead_for(session, conv.id)
        out.append(
            {
                "id": str(conv.id),
                "customer": _customer_dict(customer),
                "last": last_msg or "—",
                "status": conv.status,
                "at": _hm(conv.last_message_at),
                "temp": lead.temperature if lead else "cold",
            }
        )
    return out


@router.get("/item/{conversation_id}")
async def item_detail(conversation_id: UUID, session: AsyncSession = Depends(get_session)) -> dict:
    conv = await session.get(Conversation, conversation_id)
    customer = await session.get(Customer, conv.customer_id) if conv else None
    lead = await _lead_for(session, conversation_id)

    msgs = (
        (
            await session.execute(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at)
            )
        )
        .scalars()
        .all()
    )
    transcript = [
        {
            "role": "customer" if m.direction == "inbound" else "agent",
            "t": _hm(m.created_at),
            "text": m.content,
        }
        for m in msgs
    ]

    quote = (
        (
            await session.execute(
                select(Quote)
                .where(Quote.conversation_id == conversation_id)
                .order_by(desc(Quote.created_at))
            )
        )
        .scalars()
        .first()
    )

    tool_rows = (
        (
            await session.execute(
                select(ToolCallLog)
                .where(ToolCallLog.conversation_id == conversation_id)
                .order_by(ToolCallLog.created_at)
            )
        )
        .scalars()
        .all()
    )
    tools = [
        {
            "name": t.tool_name,
            "status": t.status,
            "ms": t.duration_ms,
            "requires_approval": t.requires_approval,
            "args": t.arguments,
            "output": t.output,
        }
        for t in tool_rows
    ]

    turn = await turn_repo.latest_for_conversation(session, conversation_id)

    return {
        "conversation_id": str(conversation_id),
        "customer": _customer_dict(customer),
        "lead": _lead_dict(lead),
        "transcript": transcript,
        "quote": _quote_dict(quote) if quote else None,
        "tools": tools,
        "trace": _trace_steps(turn),
        "trace_id": await _trace_for(session, conversation_id),
    }
