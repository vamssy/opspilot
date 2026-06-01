"""Lead endpoints (PRD §10.4) — list/get/patch/soft-delete with audit logging."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..repositories import leads as lead_repo
from .dto import LeadRead, PatchLeadRequest

router = APIRouter(prefix="/api/v1/leads", tags=["leads"])


@router.get("", response_model=list[LeadRead])
async def list_leads(
    status: str | None = None,
    temperature: str | None = None,
    assigned_to: UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> list[LeadRead]:
    rows = await lead_repo.list_leads(
        session,
        status=status,
        temperature=temperature,
        assigned_to=assigned_to,
        limit=limit,
    )
    return [LeadRead.model_validate(r) for r in rows]


@router.get("/{lead_id}", response_model=LeadRead)
async def get_lead(
    lead_id: UUID, session: AsyncSession = Depends(get_session)
) -> LeadRead:
    lead = await lead_repo.get(session, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="lead not found")
    return LeadRead.model_validate(lead)


@router.patch("/{lead_id}", response_model=LeadRead)
async def patch_lead(
    lead_id: UUID,
    body: PatchLeadRequest,
    session: AsyncSession = Depends(get_session),
) -> LeadRead:
    lead = await lead_repo.get(session, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="lead not found")
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if changes:
        try:
            await lead_repo.patch(session, lead, changes, actor_type="human")
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
    return LeadRead.model_validate(lead)


@router.delete("/{lead_id}", status_code=204)
async def delete_lead(
    lead_id: UUID, session: AsyncSession = Depends(get_session)
) -> None:
    lead = await lead_repo.get(session, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="lead not found")
    await lead_repo.soft_delete(session, lead, actor_type="human")
