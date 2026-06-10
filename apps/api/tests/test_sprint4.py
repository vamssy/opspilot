"""Sprint 4: quote lifecycle, escalation resolution, follow-up scheduler."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from sme_api.agent import run_agent_turn
from sme_api.repositories import conversations as conv_repo
from sme_api.repositories import customers as cust_repo
from sme_api.repositories import followups as fu_repo
from sme_api.repositories import leads as lead_repo
from sme_api.repositories import quotes as quote_repo
from sme_api.services.scheduler import dispatch_due_once


async def _conversation(db, phone="+971500001111"):
    cust = await cust_repo.upsert_by_phone(db, phone=phone)
    conv = await conv_repo.create(db, customer_id=cust.id)
    await db.commit()
    return conv, cust


async def _pending_quote(db, conv, cust):
    q = await quote_repo.create(
        db,
        conversation_id=conv.id,
        customer_id=cust.id,
        lead_id=None,
        line_items=[
            {
                "sku": "MAR-2BR",
                "description": "2BR Marina",
                "unit_price_aed": "145000.00",
                "quantity": 1,
            }
        ],
        discount_pct=10,  # > 5% → pending_approval
        validity_days=7,
    )
    await db.commit()
    return q


@pytest.mark.asyncio
async def test_quote_drafts_pending_then_approve_sends_card(client, db):
    conv, cust = await _conversation(db)
    quote = await _pending_quote(db, conv, cust)
    assert quote.status == "pending_approval"

    r = await client.post(f"/api/v1/quotes/{quote.id}/approve")
    assert r.status_code == 200
    assert r.json()["status"] == "sent"

    detail = await client.get(f"/api/v1/conversations/{conv.id}")
    cards = [m for m in detail.json()["messages"] if m["message_type"] == "quote_card"]
    assert len(cards) == 1
    assert "Total" in cards[0]["content"]


@pytest.mark.asyncio
async def test_quote_reject(client, db):
    conv, cust = await _conversation(db, "+971500001112")
    quote = await _pending_quote(db, conv, cust)
    r = await client.post(f"/api/v1/quotes/{quote.id}/reject")
    assert r.json()["status"] == "rejected"


@pytest.mark.asyncio
async def test_quote_pdf_renders(client, db):
    conv, cust = await _conversation(db, "+971500001113")
    quote = await _pending_quote(db, conv, cust)
    r = await client.get(f"/api/v1/quotes/{quote.id}/pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content[:4] == b"%PDF"


@pytest.mark.asyncio
async def test_escalation_resolve_returns_to_agent(client, db):
    conv, _ = await _conversation(db, "+971500001114")
    await run_agent_turn(conv.id, "I want to speak to a human please")

    open_escs = (await client.get("/api/v1/escalations?status=open")).json()
    esc = next(e for e in open_escs if e["conversation_id"] == str(conv.id))

    r = await client.post(
        f"/api/v1/escalations/{esc['id']}/resolve",
        json={"resolution_notes": "handled", "return_to_agent": True},
    )
    assert r.json()["status"] == "returned_to_agent"
    detail = await client.get(f"/api/v1/conversations/{conv.id}")
    assert detail.json()["status"] == "agent"


@pytest.mark.asyncio
async def test_followup_scheduler_dispatches_due(client, db):
    conv, cust = await _conversation(db, "+971500001115")
    lead = await lead_repo.create(
        db,
        customer_id=cust.id,
        conversation_id=conv.id,
        intent="rent",
        budget_band="50k-150k",
        urgency="this_week",
        source="property_finder",
    )
    fu, _ = await fu_repo.create(
        db,
        lead_id=lead.id,
        conversation_id=conv.id,
        scheduled_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        channel="whatsapp",
        template_id="cold_nudge",
        template_vars={"name": "Sara"},
        reason="re-engage",
    )
    # Force the schedule into the past *after* create. create() applies the DND
    # shift (21:00–08:00 GST → next 08:00), which would otherwise push this into
    # the future and make the test flaky depending on the wall-clock hour.
    fu.scheduled_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    await db.commit()

    sent = await dispatch_due_once()
    assert sent >= 1
    refreshed = await fu_repo.get(db, fu.id)
    await db.refresh(refreshed)
    assert refreshed.status == "dispatched"


@pytest.mark.asyncio
async def test_reply_supersedes_pending_followup(client, db):
    conv, cust = await _conversation(db, "+971500001116")
    lead = await lead_repo.create(
        db,
        customer_id=cust.id,
        conversation_id=conv.id,
        intent="rent",
        budget_band="50k-150k",
        urgency="exploring",
        source="referral",
    )
    fu, _ = await fu_repo.create(
        db,
        lead_id=lead.id,
        conversation_id=conv.id,
        scheduled_at=datetime.now(timezone.utc) + timedelta(days=2),
        channel="whatsapp",
        template_id="cold_nudge",
        template_vars={},
        reason="nudge",
    )
    await db.commit()

    await run_agent_turn(conv.id, "Actually I'm still interested!")
    refreshed = await fu_repo.get(db, fu.id)
    await db.refresh(refreshed)
    assert refreshed.status == "superseded"


@pytest.mark.asyncio
async def test_unknown_quote_404(client):
    r = await client.post(f"/api/v1/quotes/{uuid.uuid4()}/approve")
    assert r.status_code == 404
