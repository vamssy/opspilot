"""Escalation queue endpoints (PRD §10.7). Acknowledge/resolve land in Sprint 4."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..db.models import EscalationEvent
from ..repositories import conversations as conv_repo
from ..repositories import escalations as esc_repo
from .dto import EscalationRead

router = APIRouter(prefix="/api/v1/escalations", tags=["escalations"])


@router.get("", response_model=list[EscalationRead])
async def list_escalations(
    status: str = "open",
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> list[EscalationRead]:
    res = await session.execute(
        select(EscalationEvent)
        .where(EscalationEvent.status == status)
        .order_by(EscalationEvent.created_at.desc())
        .limit(limit)
    )
    return [EscalationRead.model_validate(e) for e in res.scalars().all()]


@router.post("/{escalation_id}/acknowledge", response_model=EscalationRead)
async def acknowledge_escalation(
    escalation_id: UUID, session: AsyncSession = Depends(get_session)
) -> EscalationRead:
    esc = await esc_repo.get(session, escalation_id)
    if esc is None:
        raise HTTPException(404, "escalation not found")
    await esc_repo.acknowledge(session, esc)
    return EscalationRead.model_validate(esc)


class ResolveRequest(BaseModel):
    resolution_notes: str | None = None
    return_to_agent: bool = True


@router.post("/{escalation_id}/resolve", response_model=EscalationRead)
async def resolve_escalation(
    escalation_id: UUID,
    body: ResolveRequest,
    session: AsyncSession = Depends(get_session),
) -> EscalationRead:
    esc = await esc_repo.get(session, escalation_id)
    if esc is None:
        raise HTTPException(404, "escalation not found")
    await esc_repo.resolve(
        session,
        esc,
        resolution_notes=body.resolution_notes,
        return_to_agent=body.return_to_agent,
    )
    # Returning control hands the conversation back to the autonomous agent.
    if body.return_to_agent:
        conv = await conv_repo.get(session, esc.conversation_id)
        if conv is not None and conv.status == "paused_for_human":
            conv.status = "agent"
    return EscalationRead.model_validate(esc)
