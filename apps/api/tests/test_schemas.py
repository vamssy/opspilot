"""Tests for the tool-call schemas — the validation layer is a core selling point
(PRD §4.4 FR-TOOL-3: malformed calls are caught at the schema layer)."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sme_schemas import (
    AgentTurn,
    CreateLeadInput,
    DraftQuoteInput,
    ScheduleFollowupInput,
    UpdateCustomerInput,
)


def test_create_lead_normalises_uae_phone():
    lead = CreateLeadInput(
        conversation_id=uuid4(),
        customer_name="Fatima",
        phone="0501234567",  # local UAE format, no country code
        intent="rent",
        budget_band="50k-150k",
        urgency="this_week",
        source="property_finder",
    )
    assert lead.phone == "+97150123456" + "7"  # +971 prefix, leading 0 dropped


def test_create_lead_rejects_bad_phone():
    with pytest.raises(ValidationError):
        CreateLeadInput(
            conversation_id=uuid4(),
            customer_name="X",  # also too short
            phone="not-a-phone",
            intent="rent",
            budget_band="50k-150k",
            urgency="this_week",
            source="property_finder",
        )


def test_update_customer_rejects_non_whitelisted_field():
    with pytest.raises(ValidationError):
        UpdateCustomerInput(customer_id=uuid4(), fields={"phone": "+971500000000"})


def test_update_customer_allows_whitelisted_field():
    upd = UpdateCustomerInput(customer_id=uuid4(), fields={"preferred_area": "Dubai Marina"})
    assert upd.fields["preferred_area"] == "Dubai Marina"


def test_draft_quote_rejects_discount_over_30():
    with pytest.raises(ValidationError):
        DraftQuoteInput(
            conversation_id=uuid4(),
            customer_id=uuid4(),
            line_items=[
                {"sku": "A1", "description": "Unit", "unit_price_aed": "100.00", "quantity": 1}
            ],
            discount_pct=45.0,
        )


def test_schedule_followup_rejects_past_time():
    with pytest.raises(ValidationError):
        ScheduleFollowupInput(
            lead_id=uuid4(),
            scheduled_at=datetime.now(timezone.utc) - timedelta(hours=1),
            channel="whatsapp",
            template_id="cold_nudge",
            reason="re-engage cold lead",
        )


def test_agent_turn_requires_reason_when_escalating():
    with pytest.raises(ValidationError):
        AgentTurn(
            conversation_id=uuid4(),
            intent="complaint",
            confidence=0.4,
            escalate=True,  # but no escalation_reason
            generated_at=datetime.now(timezone.utc),
        )
