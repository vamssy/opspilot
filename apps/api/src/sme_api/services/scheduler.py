"""In-process follow-up scheduler (PRD §4.6).

The portfolio-lean stand-in for Celery beat: a background asyncio loop that polls
for due follow-ups and dispatches them. DND-window shifting already happened at
schedule time (followups repo); here we render the templated message, deliver it
to the conversation (simulated messaging/email), mark it dispatched, and broadcast
it live. Opted-out customers are skipped.
"""

from __future__ import annotations

import asyncio

from ..db.base import get_sessionmaker
from ..logging import get_logger
from ..realtime import manager
from ..repositories import conversations as conv_repo
from ..repositories import followups as fu_repo

log = get_logger("scheduler")

# Curated, safe-by-construction templates (FR-FU-3).
TEMPLATES = {
    "cold_nudge": "Hi{name}, just following up on your enquiry — still interested? Happy to help.",
    "warm_followup": "Hi{name}, checking in on the units we discussed. Want to book a viewing?",
    "hot_followup": "Hi{name}, the unit you liked is still available — shall we proceed?",
    "default": "Hi{name}, following up on your enquiry with JLT Brokerage.",
}


def render_template(template_id: str, variables: dict | None) -> str:
    variables = variables or {}
    name = variables.get("name")
    body = TEMPLATES.get(template_id, TEMPLATES["default"])
    return body.replace("{name}", f" {name}" if name else "")


async def dispatch_due_once() -> int:
    """Dispatch all currently-due follow-ups. Returns how many were sent."""
    sm = get_sessionmaker()
    sent = 0
    async with sm() as s:
        due = await fu_repo.due_now(s)
    for fu in due:
        async with sm() as s:
            fresh = await fu_repo.get(s, fu.id)
            if fresh is None or fresh.status != "scheduled":
                continue
            conv = await conv_repo.get(s, fresh.conversation_id)
            if conv is None or conv.opted_out:
                await fu_repo.mark_cancelled(s, fresh)
                await s.commit()
                continue
            text = render_template(fresh.template_id, fresh.template_vars)
            await conv_repo.add_message(
                s,
                conversation_id=fresh.conversation_id,
                direction="outbound",
                sender_role="agent",
                content=text,
                message_type="text",
            )
            await fu_repo.mark_dispatched(s, fresh)
            await s.commit()
            sent += 1
            await manager.broadcast(
                str(fresh.conversation_id),
                {
                    "type": "message",
                    "message": {
                        "direction": "outbound",
                        "sender_role": "agent",
                        "content": text,
                        "message_type": "text",
                        "created_at": None,
                    },
                },
            )
    if sent:
        log.info("followups.dispatched", count=sent)
    return sent


async def followup_loop(interval_seconds: int = 30) -> None:
    while True:
        try:
            await dispatch_due_once()
        except Exception as e:  # noqa: BLE001 - the loop must never die
            log.error("followup_loop.error", error=str(e))
        await asyncio.sleep(interval_seconds)
