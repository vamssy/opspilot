"""Shared schemas: single source of truth for tool I/O and the agent turn.

Both the API service and (via generated TypeScript types) the frontend depend on
this package, so the contract can never drift between layers.
"""

from .agent import AgentTurn, ProposedTurn, ToolInvocation
from .enums import (
    BudgetBand,
    HandoffReason,
    Intent,
    LeadIntent,
    LeadSource,
    Temperature,
    ToolName,
    Urgency,
)
from .tools import (
    CreateLeadInput,
    CreateLeadOutput,
    DraftQuoteInput,
    DraftQuoteOutput,
    HandoffToHumanInput,
    HandoffToHumanOutput,
    PolicyChunk,
    QuoteLineItem,
    ScheduleFollowupInput,
    ScheduleFollowupOutput,
    SearchPolicyInput,
    SearchPolicyOutput,
    UpdateCustomerInput,
    UpdateCustomerOutput,
)

__all__ = [
    # agent
    "AgentTurn",
    "ProposedTurn",
    "ToolInvocation",
    # enums
    "Intent",
    "LeadIntent",
    "BudgetBand",
    "Urgency",
    "LeadSource",
    "Temperature",
    "HandoffReason",
    "ToolName",
    # tools
    "CreateLeadInput",
    "CreateLeadOutput",
    "UpdateCustomerInput",
    "UpdateCustomerOutput",
    "QuoteLineItem",
    "DraftQuoteInput",
    "DraftQuoteOutput",
    "ScheduleFollowupInput",
    "ScheduleFollowupOutput",
    "SearchPolicyInput",
    "SearchPolicyOutput",
    "PolicyChunk",
    "HandoffToHumanInput",
    "HandoffToHumanOutput",
]
