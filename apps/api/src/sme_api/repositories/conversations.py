"""Conversation + message repository."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Conversation, Message


async def create(
    session: AsyncSession, *, customer_id: uuid.UUID, channel: str = "web"
) -> Conversation:
    conv = Conversation(
        customer_id=customer_id,
        channel=channel,
        status="agent",
        last_message_at=datetime.now(timezone.utc),
    )
    session.add(conv)
    await session.flush()
    return conv


async def get(session: AsyncSession, conversation_id: uuid.UUID) -> Conversation | None:
    return await session.get(Conversation, conversation_id)


async def list_conversations(
    session: AsyncSession,
    *,
    status: str | None = None,
    limit: int = 50,
) -> list[Conversation]:
    stmt = select(Conversation)
    if status:
        stmt = stmt.where(Conversation.status == status)
    stmt = stmt.order_by(Conversation.last_message_at.desc().nullslast()).limit(limit)
    res = await session.execute(stmt)
    return list(res.scalars().all())


async def recent_messages(
    session: AsyncSession, conversation_id: uuid.UUID, *, limit: int = 50
) -> list[Message]:
    res = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    # Return chronological (oldest first) for rendering.
    return list(reversed(res.scalars().all()))


async def add_message(
    session: AsyncSession,
    *,
    conversation_id: uuid.UUID,
    direction: str,
    sender_role: str,
    content: str,
    message_type: str = "text",
    trace_id: str | None = None,
    extra: dict | None = None,
) -> Message:
    msg = Message(
        conversation_id=conversation_id,
        direction=direction,
        sender_role=sender_role,
        content=content,
        message_type=message_type,
        trace_id=trace_id,
        extra=extra,
    )
    session.add(msg)
    # Touch conversation activity + first_response stamp for outbound agent replies.
    conv = await session.get(Conversation, conversation_id)
    if conv is not None:
        now = datetime.now(timezone.utc)
        conv.last_message_at = now
        if direction == "outbound" and conv.first_response_at is None:
            conv.first_response_at = now
    await session.flush()
    return msg


async def count_by_status(session: AsyncSession) -> dict[str, int]:
    res = await session.execute(
        select(Conversation.status, func.count()).group_by(Conversation.status)
    )
    return {status: n for status, n in res.all()}
