"""Shared literal/enum vocabularies used across tool schemas and the agent turn.

Keeping these as module-level type aliases (rather than re-typing the Literal in
every model) means the DB layer, the tool schemas, and the frontend type
generation all agree on exactly one set of allowed values.
"""

from __future__ import annotations

from typing import Literal

# Intent classes the agent's `intent_classify` node may emit (PRD §5.1, §4.2 FR-LQ-5).
Intent = Literal["enquiry", "booking", "complaint", "support", "spam", "opt_out"]

# Lead-level structured intent captured on `create_lead` (PRD §5.5.1).
LeadIntent = Literal["buy", "rent", "book", "consult", "quote", "other"]

BudgetBand = Literal["<50k", "50k-150k", "150k-500k", "500k-2m", ">2m", "unspecified"]

Urgency = Literal["immediate", "this_week", "this_month", "exploring"]

LeadSource = Literal["property_finder", "instagram", "google_ads", "referral", "walk_in", "other"]

Temperature = Literal["hot", "warm", "cold"]

# Reasons the agent may hand off to a human (PRD §5.5.6). Enforced by the guard
# layer, not by prompt instruction.
HandoffReason = Literal[
    "low_confidence",
    "discount_exceeds_policy",
    "refund_request",
    "complaint",
    "explicit_request",
    "out_of_scope",
    "repeated_tool_failure",
    "pii_risk",
    "after_hours_commitment",
]

# The six tools registered for v1 (PRD §5.4 ToolInvocation.tool_name).
ToolName = Literal[
    "create_lead",
    "update_customer",
    "draft_quote",
    "schedule_followup",
    "search_policy",
    "handoff_to_human",
]
