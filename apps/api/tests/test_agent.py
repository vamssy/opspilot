"""End-to-end agent tests against the LangGraph loop + tools (mock LLM)."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select

from sme_api.agent import run_agent_turn
from sme_api.db.models import EscalationEvent, Lead, Quote, ToolCallLog


async def _new_conversation(client, phone: str) -> uuid.UUID:
    r = await client.post("/api/v1/conversations", json={"customer_phone": phone})
    return uuid.UUID(r.json()["id"])


@pytest.mark.asyncio
async def test_qualification_creates_lead(client, db):
    conv = await _new_conversation(client, "0501110001")
    await run_agent_turn(conv, "Hi, looking to rent a 2BR in Marina under 150k per year")
    res = await run_agent_turn(conv, "My name is Fatima Hassan")

    assert any(c["tool"] == "create_lead" and c["status"] == "success" for c in res.tool_calls)
    n = await db.scalar(select(func.count()).select_from(Lead).where(Lead.conversation_id == conv))
    assert n == 1


@pytest.mark.asyncio
async def test_discount_quote_creates_pending_approval_and_escalation(client, db):
    conv = await _new_conversation(client, "0501110002")
    await run_agent_turn(conv, "Looking to rent a 2BR in Marina under 150k")
    await run_agent_turn(conv, "My name is Omar Khaled")
    res = await run_agent_turn(conv, "Can I get a quote for the Marina unit with a discount?")

    assert any(c["tool"] == "draft_quote" and c["status"] == "success" for c in res.tool_calls)
    quote_status = await db.scalar(
        select(Quote.status).where(Quote.conversation_id == conv)
    )
    assert quote_status == "pending_approval"
    escalations = await db.scalar(
        select(func.count()).select_from(EscalationEvent).where(
            EscalationEvent.conversation_id == conv
        )
    )
    assert escalations >= 1  # the approval handoff
    assert res.escalated is False  # conversation not paused for a quote approval


@pytest.mark.asyncio
async def test_explicit_human_request_escalates_and_pauses(client, db):
    conv = await _new_conversation(client, "0501110003")
    res = await run_agent_turn(conv, "I want to speak to a human please")
    assert res.escalated is True
    # Conversation paused for human.
    detail = await client.get(f"/api/v1/conversations/{conv}")
    assert detail.json()["status"] == "paused_for_human"


@pytest.mark.asyncio
async def test_opt_out_stops_agent(client, db):
    conv = await _new_conversation(client, "0501110004")
    res = await run_agent_turn(conv, "stop")
    assert res.opted_out is True
    detail = await client.get(f"/api/v1/conversations/{conv}")
    assert detail.json()["opted_out"] is True


@pytest.mark.asyncio
async def test_complaint_escalates(client, db):
    conv = await _new_conversation(client, "0501110005")
    res = await run_agent_turn(conv, "This is terrible, I want a refund immediately")
    assert res.escalated is True


@pytest.mark.asyncio
async def test_every_turn_logs_tool_calls_for_replay(client, db):
    conv = await _new_conversation(client, "0501110006")
    await run_agent_turn(conv, "Looking to rent in JLT around 85k")
    await run_agent_turn(conv, "My name is Priya Nair")
    # Tool calls are persisted and queryable (TG-3 replayability).
    n = await db.scalar(
        select(func.count()).select_from(ToolCallLog).where(ToolCallLog.conversation_id == conv)
    )
    assert n >= 1
    tc = await client.get(f"/api/v1/conversations/{conv}/tool-calls")
    assert tc.status_code == 200
    assert all("trace_id" in c for c in tc.json())
