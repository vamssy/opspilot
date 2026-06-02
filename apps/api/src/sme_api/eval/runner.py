"""Evaluation runner (PRD §11).

Replays each labelled case through the real agent loop, then scores:
- tool-call success rate (valid schema + executed)
- escalation precision / recall (vs "should escalate" labels)
- intent accuracy
- qualification field accuracy (extracted lead fields vs ground truth)
- lead-decision accuracy (did we create a lead exactly when we should)
- grounding pass rate (priced/policy answers contain the KB fact)
- a CSAT proxy

Runs against whatever provider is configured (deterministic on the mock, so it's
a stable CI gate). Each run is persisted to `eval_runs` for the dashboard trend.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select

from ..agent import run_agent_turn
from ..config import get_settings
from ..db.base import get_sessionmaker
from ..db.models import EvalRun, Message, ToolCallLog
from ..repositories import conversations as conv_repo
from ..repositories import customers as cust_repo
from ..repositories import leads as lead_repo

# Baseline gate (calibrated to the deterministic mock). The PRD §11.3 targets
# apply to a production-grade model; these guard against regressions in CI.
THRESHOLDS = {
    "tool_call_success_rate": 0.95,
    "escalation_precision": 0.85,
    "escalation_recall": 0.85,
    "intent_accuracy": 0.85,
    "qualification_field_accuracy": 0.85,
    "lead_decision_accuracy": 0.85,
    "grounding_pass_rate": 0.85,
    "csat_proxy": 4.0,
}

_LEAD_FIELDS = ("intent", "budget_band", "urgency", "source")


@dataclass
class EvalReport:
    metrics: dict[str, float]
    passed: bool
    failures: list[str]
    details: list[dict[str, Any]] = field(default_factory=list)


async def _run_case(run_token: str, index: int, case: dict) -> dict:
    sm = get_sessionmaker()
    phone = f"+99{run_token}{index:03d}"
    async with sm() as s:
        cust = await cust_repo.upsert_by_phone(s, phone=phone)
        conv = await conv_repo.create(s, customer_id=cust.id)
        await s.commit()
        conv_id = conv.id

    last_intent = None
    for turn in case["turns"]:
        res = await run_agent_turn(conv_id, turn)
        last_intent = res.intent

    async with sm() as s:
        conv = await conv_repo.get(s, conv_id)
        lead = await lead_repo.get_by_conversation(s, conv_id)
        tool_rows = (
            (
                await s.execute(
                    select(ToolCallLog.status).where(ToolCallLog.conversation_id == conv_id)
                )
            )
            .scalars()
            .all()
        )
        out_msgs = (
            (
                await s.execute(
                    select(Message.content).where(
                        Message.conversation_id == conv_id, Message.direction == "outbound"
                    )
                )
            )
            .scalars()
            .all()
        )

    expect = case["expect"]
    predicted_escalate = conv.status == "paused_for_human"
    lead_created = lead is not None
    reply_blob = "\n".join(out_msgs)

    # Per-field qualification accuracy (only when a lead is expected).
    field_acc = None
    if expect.get("lead") and lead is not None:
        exp = expect["lead"]
        correct = sum(1 for f in _LEAD_FIELDS if f in exp and getattr(lead, f) == exp[f])
        total = sum(1 for f in _LEAD_FIELDS if f in exp)
        field_acc = correct / total if total else None

    grounding_ok = None
    if "reply_contains" in expect:
        grounding_ok = all(sub in reply_blob for sub in expect["reply_contains"])

    tool_total = len(tool_rows)
    tool_success = sum(1 for s_ in tool_rows if s_ == "success")

    return {
        "id": case["id"],
        "predicted_escalate": predicted_escalate,
        "should_escalate": expect.get("should_escalate", False),
        "final_intent": last_intent,
        "expected_intent": expect.get("final_intent"),
        "lead_created": lead_created,
        "expected_lead_created": expect.get("lead_created"),
        "field_acc": field_acc,
        "grounding_ok": grounding_ok,
        "tool_total": tool_total,
        "tool_success": tool_success,
    }


def _aggregate(rows: list[dict]) -> dict[str, float]:
    # Escalation precision/recall.
    tp = sum(1 for r in rows if r["predicted_escalate"] and r["should_escalate"])
    fp = sum(1 for r in rows if r["predicted_escalate"] and not r["should_escalate"])
    fn = sum(1 for r in rows if not r["predicted_escalate"] and r["should_escalate"])
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0

    intent_cases = [r for r in rows if r["expected_intent"] is not None]
    intent_hits = sum(1 for r in intent_cases if r["final_intent"] == r["expected_intent"])
    intent_acc = intent_hits / len(intent_cases) if intent_cases else 1.0

    lead_dec = sum(
        1
        for r in rows
        if r["expected_lead_created"] is None
        or r["lead_created"] == r["expected_lead_created"]
    ) / len(rows)

    field_rows = [r["field_acc"] for r in rows if r["field_acc"] is not None]
    field_acc = sum(field_rows) / len(field_rows) if field_rows else 1.0

    ground_rows = [r["grounding_ok"] for r in rows if r["grounding_ok"] is not None]
    grounding = sum(1 for g in ground_rows if g) / len(ground_rows) if ground_rows else 1.0

    tt = sum(r["tool_total"] for r in rows)
    ts = sum(r["tool_success"] for r in rows)
    tool_rate = ts / tt if tt else 1.0

    # CSAT proxy: start at 5, penalise each wrong dimension.
    csat_scores = []
    for r in rows:
        s_ = 5.0
        exp_lead = r["expected_lead_created"]
        if exp_lead is not None and r["lead_created"] != exp_lead:
            s_ -= 1.5
        if r["predicted_escalate"] != r["should_escalate"]:
            s_ -= 2.0
        if r["grounding_ok"] is False:
            s_ -= 2.0
        if r["expected_intent"] and r["final_intent"] != r["expected_intent"]:
            s_ -= 0.5
        csat_scores.append(max(1.0, s_))
    csat = sum(csat_scores) / len(csat_scores)

    return {
        "tool_call_success_rate": round(tool_rate, 4),
        "escalation_precision": round(precision, 4),
        "escalation_recall": round(recall, 4),
        "intent_accuracy": round(intent_acc, 4),
        "qualification_field_accuracy": round(field_acc, 4),
        "lead_decision_accuracy": round(lead_dec, 4),
        "grounding_pass_rate": round(grounding, 4),
        "csat_proxy": round(csat, 2),
    }


async def run_eval(cases: list[dict], *, persist: bool = True) -> EvalReport:
    # A per-run phone prefix keeps each case's customer unique, so the 30-day
    # create_lead dedup never suppresses a lead across repeated eval runs.
    run_token = str(int(time.time()))[-8:]
    rows = [await _run_case(run_token, i, c) for i, c in enumerate(cases)]
    metrics = _aggregate(rows)

    failures = [
        f"{k}={metrics[k]} < {thr}" for k, thr in THRESHOLDS.items() if metrics.get(k, 0) < thr
    ]
    passed = not failures

    if persist:
        s = get_settings()
        model = (
            s.anthropic_model
            if s.llm_provider == "anthropic"
            else (s.llm_model or s.llm_provider if s.llm_provider != "mock" else None)
        )
        sm = get_sessionmaker()
        async with sm() as session:
            session.add(
                EvalRun(
                    provider=s.llm_provider,
                    model=model,
                    num_cases=len(cases),
                    metrics=metrics,
                    passed=passed,
                    git_sha=os.environ.get("GIT_SHA"),
                )
            )
            await session.commit()

    return EvalReport(metrics=metrics, passed=passed, failures=failures, details=rows)
