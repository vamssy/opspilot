"""Audit trail helper (PRD FR-CRM-4).

Every mutating write to Lead / Quote / Customer records a before/after diff with
the actor, in the *same* AsyncSession (and therefore the same transaction) as the
change — so an audit row can never be lost relative to the write it describes.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import AuditLog


def _jsonable(v: Any) -> Any:
    # Audit diffs are stored as JSONB; coerce non-JSON-native values to str.
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return str(v)


def diff_dict(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """{field: {"from": old, "to": new}} for fields that actually changed."""
    changed: dict[str, Any] = {}
    for key in set(before) | set(after):
        b, a = before.get(key), after.get(key)
        if b != a:
            changed[key] = {"from": _jsonable(b), "to": _jsonable(a)}
    return changed


async def record_audit(
    session: AsyncSession,
    *,
    table_name: str,
    row_id: uuid.UUID,
    action: str,  # insert | update | soft_delete
    diff: dict[str, Any],
    actor_type: str = "agent",
    actor_id: uuid.UUID | None = None,
) -> None:
    session.add(
        AuditLog(
            table_name=table_name,
            row_id=row_id,
            action=action,
            actor_type=actor_type,
            actor_id=actor_id,
            diff=diff,
        )
    )
