"""Follow-up endpoints (PRD §10.6)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..repositories import followups as fu_repo
from .dto import FollowUpRead

router = APIRouter(prefix="/api/v1/followups", tags=["followups"])


@router.get("", response_model=list[FollowUpRead])
async def list_followups(
    status: str = "scheduled",
    session: AsyncSession = Depends(get_session),
) -> list[FollowUpRead]:
    rows = await fu_repo.list_followups(session, status=status)
    return [FollowUpRead.model_validate(f) for f in rows]


@router.post("/{followup_id}/cancel", response_model=FollowUpRead)
async def cancel_followup(
    followup_id: UUID, session: AsyncSession = Depends(get_session)
) -> FollowUpRead:
    fu = await fu_repo.get(session, followup_id)
    if fu is None:
        raise HTTPException(404, "followup not found")
    await fu_repo.mark_cancelled(session, fu)
    return FollowUpRead.model_validate(fu)
