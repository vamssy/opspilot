"""Customer repository — idempotent upsert keyed on phone (PRD FR-CRM-2)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Customer


async def get(session: AsyncSession, customer_id: uuid.UUID) -> Customer | None:
    return await session.get(Customer, customer_id)


async def get_by_phone(session: AsyncSession, phone: str) -> Customer | None:
    res = await session.execute(select(Customer).where(Customer.phone == phone))
    return res.scalar_one_or_none()


async def upsert_by_phone(
    session: AsyncSession, *, phone: str, name: str | None = None, email: str | None = None
) -> Customer:
    """Insert or fetch the customer for `phone`. Uses Postgres ON CONFLICT so two
    concurrent inserts of the same phone can never create duplicate rows
    (FR-CRM-2) — the UNIQUE(phone) constraint + DO UPDATE makes it atomic."""
    stmt = (
        pg_insert(Customer)
        .values(phone=phone, name=name, email=email)
        .on_conflict_do_update(
            index_elements=[Customer.phone],
            # No-op update of phone lets us RETURNING the existing row without
            # clobbering name/email that may already be richer than this call's.
            set_={"phone": phone},
        )
        .returning(Customer.id)
    )
    res = await session.execute(stmt)
    customer_id = res.scalar_one()
    await session.flush()
    customer = await session.get(Customer, customer_id)
    assert customer is not None
    return customer


async def list_customers(session: AsyncSession, *, limit: int = 50) -> list[Customer]:
    res = await session.execute(
        select(Customer).order_by(Customer.created_at.desc()).limit(limit)
    )
    return list(res.scalars().all())
