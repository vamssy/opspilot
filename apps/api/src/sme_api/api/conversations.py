"""Conversation + message endpoints (PRD §10.1, §10.2)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..db.models import ToolCallLog
from ..repositories import conversations as conv_repo
from ..repositories import customers as cust_repo
from ..util import normalize_phone
from .dto import (
    ConversationDetail,
    ConversationRead,
    CreateConversationRequest,
    MessageRead,
    ToolCallRead,
)

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


@router.post("", response_model=ConversationRead, status_code=201)
async def create_conversation(
    body: CreateConversationRequest,
    session: AsyncSession = Depends(get_session),
) -> ConversationRead:
    phone = normalize_phone(body.customer_phone)
    customer = await cust_repo.upsert_by_phone(session, phone=phone)
    conv = await conv_repo.create(session, customer_id=customer.id, channel=body.channel)
    if body.initial_message:
        await conv_repo.add_message(
            session,
            conversation_id=conv.id,
            direction="inbound",
            sender_role="customer",
            content=body.initial_message,
        )
    return ConversationRead.model_validate(conv)


@router.get("", response_model=list[ConversationRead])
async def list_conversations(
    status: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> list[ConversationRead]:
    rows = await conv_repo.list_conversations(session, status=status, limit=limit)
    return [ConversationRead.model_validate(r) for r in rows]


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> ConversationDetail:
    conv = await conv_repo.get(session, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="conversation not found")
    msgs = await conv_repo.recent_messages(session, conversation_id, limit=50)
    # Build from the base fields + the messages we explicitly loaded. Validating
    # the ORM object directly would lazy-load `conv.messages` outside the async
    # greenlet context and raise MissingGreenlet.
    base = ConversationRead.model_validate(conv)
    return ConversationDetail(
        **base.model_dump(),
        messages=[MessageRead.model_validate(m) for m in msgs],
    )


@router.get("/{conversation_id}/tool-calls", response_model=list[ToolCallRead])
async def list_tool_calls(
    conversation_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> list[ToolCallRead]:
    """Ordered tool-call log for a conversation — powers the dashboard replay
    view (PRD §10.3)."""
    res = await session.execute(
        select(ToolCallLog)
        .where(ToolCallLog.conversation_id == conversation_id)
        .order_by(ToolCallLog.created_at.asc())
    )
    return [ToolCallRead.model_validate(t) for t in res.scalars().all()]
