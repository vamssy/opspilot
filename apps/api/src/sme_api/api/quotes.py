"""Quote lifecycle endpoints (PRD §10.5, §4.5).

The approval flow: a quote drafted over policy enters `pending_approval`; the
owner approves, which transitions it to approved → sent, posts the quote card to
the customer's conversation (broadcast live over WebSocket), and resolves the
linked approval escalation.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..realtime import manager
from ..repositories import conversations as conv_repo
from ..repositories import customers as cust_repo
from ..repositories import escalations as esc_repo
from ..repositories import quotes as quote_repo
from ..services.quote_render import build_card_text, build_pdf
from .dto import QuoteRead

router = APIRouter(prefix="/api/v1/quotes", tags=["quotes"])


@router.get("", response_model=list[QuoteRead])
async def list_quotes(
    status: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[QuoteRead]:
    rows = await quote_repo.list_quotes(session, status=status)
    return [QuoteRead.model_validate(q) for q in rows]


@router.get("/{quote_id}", response_model=QuoteRead)
async def get_quote(quote_id: UUID, session: AsyncSession = Depends(get_session)) -> QuoteRead:
    quote = await quote_repo.get(session, quote_id)
    if quote is None:
        raise HTTPException(404, "quote not found")
    return QuoteRead.model_validate(quote)


@router.get("/{quote_id}/pdf")
async def quote_pdf(quote_id: UUID, session: AsyncSession = Depends(get_session)) -> Response:
    quote = await quote_repo.get(session, quote_id)
    if quote is None:
        raise HTTPException(404, "quote not found")
    customer = await cust_repo.get(session, quote.customer_id)
    pdf = build_pdf(quote, customer)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="quote-{str(quote.id)[:8]}.pdf"'},
    )


async def _deliver(session: AsyncSession, quote) -> None:
    """Mark a quote sent, post the card to the conversation, resolve the approval
    escalation, and broadcast the card live."""
    await quote_repo.mark_sent(session, quote, actor_id=None)
    card = build_card_text(quote)
    await conv_repo.add_message(
        session,
        conversation_id=quote.conversation_id,
        direction="outbound",
        sender_role="agent",
        content=card,
        message_type="quote_card",
        extra={"quote_id": str(quote.id)},
    )
    await esc_repo.resolve_open_for_conversation(
        session, quote.conversation_id, reason_code="discount_exceeds_policy"
    )
    await manager.broadcast(
        str(quote.conversation_id),
        {
            "type": "message",
            "message": {
                "direction": "outbound",
                "sender_role": "agent",
                "content": card,
                "message_type": "quote_card",
                "created_at": quote.sent_at.isoformat() if quote.sent_at else None,
            },
        },
    )


@router.post("/{quote_id}/approve", response_model=QuoteRead)
async def approve_quote(quote_id: UUID, session: AsyncSession = Depends(get_session)) -> QuoteRead:
    """Owner approves a pending quote → approved → sent → delivered to customer."""
    quote = await quote_repo.get(session, quote_id)
    if quote is None:
        raise HTTPException(404, "quote not found")
    try:
        await quote_repo.approve(session, quote, actor_id=None)
        await _deliver(session, quote)
    except ValueError as e:
        raise HTTPException(409, str(e)) from e
    return QuoteRead.model_validate(quote)


@router.post("/{quote_id}/send", response_model=QuoteRead)
async def send_quote(quote_id: UUID, session: AsyncSession = Depends(get_session)) -> QuoteRead:
    """Deliver an already-approved quote (idempotent-ish manual send)."""
    quote = await quote_repo.get(session, quote_id)
    if quote is None:
        raise HTTPException(404, "quote not found")
    try:
        await _deliver(session, quote)
    except ValueError as e:
        raise HTTPException(409, str(e)) from e
    return QuoteRead.model_validate(quote)


@router.post("/{quote_id}/reject", response_model=QuoteRead)
async def reject_quote(quote_id: UUID, session: AsyncSession = Depends(get_session)) -> QuoteRead:
    quote = await quote_repo.get(session, quote_id)
    if quote is None:
        raise HTTPException(404, "quote not found")
    try:
        await quote_repo.reject(session, quote, actor_id=None)
    except ValueError as e:
        raise HTTPException(409, str(e)) from e
    return QuoteRead.model_validate(quote)
