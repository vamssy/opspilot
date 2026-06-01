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


_WRITABLE = {"name", "email", "preferred_language", "preferred_area", "notes", "do_not_contact"}


async def update_fields(
    session: AsyncSession,
    customer: Customer,
    fields: dict,
    *,
    actor_type: str = "agent",
) -> list[str]:
    """Patch whitelisted customer fields with an audit diff (FR-CRM-4).
    Returns the list of fields actually changed."""
    from .audit import diff_dict, record_audit

    bad = set(fields) - _WRITABLE
    if bad:
        raise ValueError(f"Field(s) not allowed: {sorted(bad)}")

    before = {k: getattr(customer, k) for k in fields}
    for k, v in fields.items():
        setattr(customer, k, v)
    after = {k: getattr(customer, k) for k in fields}

    d = diff_dict(before, after)
    if d:
        await record_audit(
            session,
            table_name="customers",
            row_id=customer.id,
            action="update",
            diff=d,
            actor_type=actor_type,
        )
    await session.flush()
    return list(d.keys())


async def list_customers(session: AsyncSession, *, limit: int = 50) -> list[Customer]:
    res = await session.execute(select(Customer).order_by(Customer.created_at.desc()).limit(limit))
    return list(res.scalars().all())
