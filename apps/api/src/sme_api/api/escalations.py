"""Escalation queue endpoints (PRD §10.7). Acknowledge/resolve land in Sprint 4."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..db.models import EscalationEvent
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
