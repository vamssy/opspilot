"""Agent turn entrypoint used by the WebSocket/API layer.

One inbound customer message → one agent turn. We persist the inbound message
first (its own transaction, so it's never lost), then run the LangGraph turn in a
second transaction that also writes tool effects + the outbound message and
commits atomically.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from ..db.base import get_sessionmaker
from ..llm import get_llm_client
from ..observability import new_trace_id
from ..repositories import agent_turns as turn_repo
from ..repositories import conversations as conv_repo
from ..repositories import customers as cust_repo
from ..repositories import followups as fu_repo
from ..repositories import leads as lead_repo
from ..tools import registry
from .graph import AgentGraph
from .state import AgentState


@dataclass
class TurnResult:
    trace_id: str
    turn_id: str
    intent: str | None
    final_reply: str | None
    message_type: str
    escalated: bool
    opted_out: bool
    tool_calls: list[dict]


def _role(direction: str) -> str:
    return "user" if direction == "inbound" else "assistant"


async def run_agent_turn(conversation_id: uuid.UUID, inbound_text: str) -> TurnResult:
    sm = get_sessionmaker()
    trace_id = new_trace_id()
    turn_id = uuid.uuid4()

    # 1. Persist the inbound message in its own transaction.
    async with sm() as s:
        conv = await conv_repo.get(s, conversation_id)
        if conv is None:
            raise ValueError("conversation not found")
        if conv.opted_out:
            return TurnResult(trace_id, str(turn_id), "opt_out", None, "text", False, True, [])
        await conv_repo.add_message(
            s,
            conversation_id=conversation_id,
            direction="inbound",
            sender_role="customer",
            content=inbound_text,
            trace_id=trace_id,
        )
        # A reply makes any pending follow-ups moot (FR-FU-2).
        await fu_repo.supersede_open_for_conversation(s, conversation_id)
        await s.commit()

    # 2. Run the turn in a fresh transaction.
    async with sm() as s:
        conv = await conv_repo.get(s, conversation_id)
        customer = await cust_repo.get(s, conv.customer_id)
        lead = await lead_repo.get_by_conversation(s, conversation_id)
        msgs = await conv_repo.recent_messages(s, conversation_id, limit=20)

        known: dict = {}
        if customer and customer.name:
            known["name"] = customer.name
        if customer and customer.preferred_area:
            known["preferred_area"] = customer.preferred_area
        if lead:
            known["budget_band"] = lead.budget_band
            known["intent"] = lead.intent

        state: AgentState = {
            "conversation_id": str(conversation_id),
            "customer_id": str(conv.customer_id),
            "customer_phone": customer.phone if customer else "+971500000000",
            "lead_id": str(lead.id) if lead else None,
            "lead_exists": lead is not None,
            "known": known,
            "history": [{"role": _role(m.direction), "content": m.content} for m in msgs],
            "inbound_text": inbound_text,
            "trace_id": trace_id,
            "turn_id": str(turn_id),
            "retries": 0,
        }

        graph = AgentGraph(session=s, llm=get_llm_client(), registry=registry)
        final = await graph.run(state)

        reply = final.get("final_reply")
        msg_type = final.get("final_message_type", "text")
        escalated = bool(final.get("escalated"))
        opted_out = bool(final.get("opted_out"))

        if opted_out and conv:
            conv.opted_out = True
        if escalated and conv:
            conv.status = "paused_for_human"

        if reply:
            await conv_repo.add_message(
                s,
                conversation_id=conversation_id,
                direction="outbound",
                sender_role="human_operator" if escalated else "agent",
                content=reply,
                message_type=msg_type,
                trace_id=trace_id,
            )

        # Persist the real per-node LangGraph trace for this turn (FR-DASH-4).
        await turn_repo.record(
            s,
            conversation_id=conversation_id,
            turn_id=turn_id,
            trace_id=trace_id,
            intent=final.get("intent"),
            confidence=final.get("confidence"),
            escalated=escalated,
            escalation_reason=final.get("escalation_reason"),
            steps=final.get("trace_steps", []),
        )
        await s.commit()

        tool_calls = [
            {"tool": r.tool_name, "status": r.status, "output": r.output, "error": r.error}
            for r in final.get("tool_results", [])
        ]

    return TurnResult(
        trace_id=trace_id,
        turn_id=str(turn_id),
        intent=final.get("intent"),
        final_reply=reply,
        message_type=msg_type,
        escalated=escalated,
        opted_out=opted_out,
        tool_calls=tool_calls,
    )
