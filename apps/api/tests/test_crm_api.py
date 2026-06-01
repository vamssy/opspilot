"""Integration tests for the CRM API against a real Postgres test database."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_create_conversation_upserts_customer(client):
    # Two conversations for the same phone must reuse one customer (FR-CRM-2).
    r1 = await client.post(
        "/api/v1/conversations",
        json={"customer_phone": "0501234567", "initial_message": "Hi"},
    )
    assert r1.status_code == 201
    r2 = await client.post(
        "/api/v1/conversations",
        json={"customer_phone": "+971501234567"},  # same number, E.164 form
    )
    assert r2.status_code == 201
    assert r1.json()["customer_id"] == r2.json()["customer_id"]


@pytest.mark.asyncio
async def test_conversation_detail_returns_messages(client):
    r = await client.post(
        "/api/v1/conversations",
        json={"customer_phone": "0509999999", "initial_message": "2BR Marina?"},
    )
    conv_id = r.json()["id"]
    detail = await client.get(f"/api/v1/conversations/{conv_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert len(body["messages"]) == 1
    assert body["messages"][0]["content"] == "2BR Marina?"


@pytest.mark.asyncio
async def test_get_missing_conversation_404(client):
    import uuid

    r = await client.get(f"/api/v1/conversations/{uuid.uuid4()}")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_metrics_today_shape(client):
    r = await client.get("/api/v1/metrics/today")
    assert r.status_code == 200
    body = r.json()
    for key in (
        "leads_created",
        "hot_leads",
        "pending_approvals",
        "open_escalations",
        "conversations_total",
    ):
        assert key in body


@pytest.mark.asyncio
async def test_list_conversations_status_filter(client):
    await client.post("/api/v1/conversations", json={"customer_phone": "0501112222"})
    agent = await client.get("/api/v1/conversations?status=agent")
    closed = await client.get("/api/v1/conversations?status=closed")
    assert len(agent.json()) == 1
    assert len(closed.json()) == 0
