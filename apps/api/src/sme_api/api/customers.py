"""Customer endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..repositories import customers as cust_repo
from .dto import CustomerRead

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])


@router.get("", response_model=list[CustomerRead])
async def list_customers(
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> list[CustomerRead]:
    rows = await cust_repo.list_customers(session, limit=limit)
    return [CustomerRead.model_validate(r) for r in rows]


@router.get("/{customer_id}", response_model=CustomerRead)
async def get_customer(
    customer_id: UUID, session: AsyncSession = Depends(get_session)
) -> CustomerRead:
    customer = await cust_repo.get(session, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="customer not found")
    return CustomerRead.model_validate(customer)
