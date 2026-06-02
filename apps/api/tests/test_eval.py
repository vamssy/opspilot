"""Tests for the evaluation runner and the eval-results endpoint."""

from __future__ import annotations

import pytest

from sme_api.eval import run_eval
from sme_api.services.kb_ingest import Document, ingest

GROUND_DOC = Document(
    namespace="policy",
    source="commission.md",
    text="The agency commission for residential rentals is 5% of the annual rent.",
)

CASES = [
    {
        "id": "lead",
        "turns": ["I want to rent a 2BR in Marina, 140k per year. My name is Fatima Hassan"],
        "expect": {
            "final_intent": "enquiry",
            "should_escalate": False,
            "lead_created": True,
            "lead": {"intent": "rent", "budget_band": "50k-150k"},
        },
    },
    {"id": "human", "turns": ["I want to speak to a human"], "expect": {"should_escalate": True}},
    {
        "id": "ground",
        "turns": ["What's the commission on a rental?"],
        "expect": {"should_escalate": False, "reply_contains": ["5%"]},
    },
]


@pytest.mark.asyncio
async def test_eval_runner_scores_metrics(client, db):
    await ingest(db, [GROUND_DOC])
    await db.commit()

    report = await run_eval(CASES, persist=False)
    m = report.metrics
    # The escalation case is the only "should escalate" → recall must be perfect.
    assert m["escalation_recall"] == 1.0
    # The lead case extracts intent+budget correctly.
    assert m["qualification_field_accuracy"] == 1.0
    # The grounding case answers from the KB.
    assert m["grounding_pass_rate"] == 1.0
    assert 0.0 <= m["csat_proxy"] <= 5.0


@pytest.mark.asyncio
async def test_eval_run_persists_and_is_listed(client, db):
    await ingest(db, [GROUND_DOC])
    await db.commit()
    await run_eval(CASES, persist=True)

    r = await client.get("/api/v1/metrics/evals")
    assert r.status_code == 200
    runs = r.json()
    assert len(runs) >= 1
    assert "tool_call_success_rate" in runs[0]["metrics"]
