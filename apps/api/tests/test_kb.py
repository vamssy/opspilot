"""Sprint 5: KB ingestion, pgvector retrieval, and grounded answers."""

from __future__ import annotations

import uuid

import pytest

from sme_api.agent import run_agent_turn
from sme_api.embeddings import get_embedder
from sme_api.repositories import conversations as conv_repo
from sme_api.repositories import customers as cust_repo
from sme_api.repositories import kb as kb_repo
from sme_api.services.kb_ingest import Document, ingest

DOCS = [
    Document(
        namespace="policy",
        source="commission.md",
        text="The agency commission for residential rentals is 5% of the annual rent.",
    ),
    Document(
        namespace="inventory",
        source="listings.md",
        text="Dubai Marina 2-bedroom apartment, annual rent AED 145,000, available now.",
    ),
]


@pytest.mark.asyncio
async def test_ingest_and_cosine_search(db):
    n = await ingest(db, DOCS)
    await db.commit()
    assert n >= 2

    vec = get_embedder().embed_one("what is the commission for renting?")
    hits = await kb_repo.search(db, embedding=vec, top_k=2)
    assert hits
    top_chunk, top_score = hits[0]
    assert "5%" in top_chunk.text
    assert top_score > 0.1


@pytest.mark.asyncio
async def test_namespace_filter_returns_no_results(db):
    await ingest(db, [DOCS[0]])  # only a policy doc
    await db.commit()
    vec = get_embedder().embed_one("any apartments available?")
    hits = await kb_repo.search(db, embedding=vec, namespace="inventory", top_k=4)
    assert hits == []


@pytest.mark.asyncio
async def test_agent_answers_pricing_from_kb(client, db):
    await ingest(db, DOCS)
    await db.commit()
    cust = await cust_repo.upsert_by_phone(db, phone="+971500004444")
    conv = await conv_repo.create(db, customer_id=cust.id)
    await db.commit()

    res = await run_agent_turn(conv.id, "What's the commission on a rental?")
    # The answer must be grounded in the KB fact, not invented.
    assert res.final_reply is not None
    assert "5%" in res.final_reply


@pytest.mark.asyncio
async def test_search_policy_tool_returns_chunks(db):
    await ingest(db, DOCS)
    await db.commit()
    from sme_api.tools import registry
    from sme_api.tools.registry import ToolContext

    spec = registry.get("search_policy")
    ctx = ToolContext(
        session=db,
        conversation_id=uuid.uuid4(),
        customer_id=None,
        lead_id=None,
        turn_id=uuid.uuid4(),
        trace_id="tr_test",
    )
    out = await spec.handler(spec.input_model(query="commission for rentals"), ctx)
    assert out.no_results is False
    assert any("5%" in c.text for c in out.chunks)
