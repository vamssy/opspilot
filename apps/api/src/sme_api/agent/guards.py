"""The deterministic guard layer (PRD §5.2, §5.3).

Escalation is enforced here as code the LLM cannot override — not as a line in a
prompt. Given the planned `AgentTurn`, the guard decides whether the turn must be
escalated to a human, and why. The orchestrator routes on this decision.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from sme_schemas import AgentTurn

from ..tools.registry import ToolRegistry

CONFIDENCE_FLOOR = 0.6  # PRD §5.2

OPT_OUT_RE = re.compile(r"\b(stop|unsubscribe|opt[\s-]?out|remove me)\b", re.I)
SPAM_RE = re.compile(r"(https?://\S+){2,}|\b(crypto|forex|loan offer|viagra)\b", re.I)
EXPLICIT_HUMAN_RE = re.compile(
    r"\b(speak|talk|connect)\b.*\b(human|person|agent|someone|representative)\b"
    r"|\b(real person|human please)\b",
    re.I,
)

# Terms that force escalation regardless of model confidence (PRD §5.2).
LEXICON = {
    "refund_request": re.compile(r"\b(refund|money back|chargeback|reimburse)\b", re.I),
    "out_of_scope": re.compile(
        r"\b(lawyer|legal|lawsuit|contract dispute|sue|court"
        r"|prescription|diagnos|medical|symptom)\b",
        re.I,
    ),
}


@dataclass
class GuardDecision:
    escalate: bool
    reason: str | None = None
    summary: str | None = None


def detect_opt_out(text: str) -> bool:
    return bool(OPT_OUT_RE.search(text))


def detect_spam(text: str) -> bool:
    return bool(SPAM_RE.search(text))


def evaluate(turn: AgentTurn, *, last_message: str, registry: ToolRegistry) -> GuardDecision:
    """Run the guard checks in priority order; first hit wins."""
    # The model already asked to escalate.
    if turn.escalate:
        return GuardDecision(
            True, turn.escalation_reason or "low_confidence", turn.escalation_reason
        )

    # Explicit human request from the customer.
    if EXPLICIT_HUMAN_RE.search(last_message):
        return GuardDecision(True, "explicit_request", "Customer asked for a human.")

    # Hard lexicon (refund / legal / medical).
    for reason, pat in LEXICON.items():
        if pat.search(last_message):
            return GuardDecision(True, reason, f"Lexicon trigger: {reason}.")

    # Complaint intent.
    if turn.intent == "complaint":
        return GuardDecision(True, "complaint", "Complaint intent detected.")

    # Low model confidence.
    if turn.confidence < CONFIDENCE_FLOOR:
        return GuardDecision(
            True, "low_confidence", f"Plan confidence {turn.confidence:.2f} below floor."
        )

    # NOTE: approval-needed tools (e.g. draft_quote over the discount/total policy)
    # are NOT escalated here. The draft is created as `pending_approval` and an
    # approval handoff is raised *after* dispatch (see AgentGraph.tool_dispatch),
    # so the customer still gets their draft and the owner gets an approval task —
    # without pausing the conversation.
    return GuardDecision(False)
