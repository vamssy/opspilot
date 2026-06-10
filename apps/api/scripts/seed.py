"""Seed the CRM with demo data for a Dubai real-estate brokerage.

Run from repo root:  .venv/bin/python apps/api/scripts/seed.py

Wipes the data tables first so it's safe to re-run. Produces 10 customers,
20 conversations, 30+ messages, plus leads / escalations / a pending-approval
quote so the dashboard tiles and metrics render non-trivially.
"""

from __future__ import annotations

import asyncio
import os

# Seed deterministically regardless of the configured runtime provider: the
# flagship conversation below is driven through the real agent loop, and we want
# the mock LLM (no API key, no rate limit, reproducible) for that.
os.environ["LLM_PROVIDER"] = "mock"

from datetime import date, datetime, timedelta, timezone  # noqa: E402
from decimal import Decimal  # noqa: E402

from sqlalchemy import text  # noqa: E402

from sme_api.agent import run_agent_turn  # noqa: E402
from sme_api.db.base import get_sessionmaker  # noqa: E402
from sme_api.db.models import (  # noqa: E402
    Conversation,
    Customer,
    EscalationEvent,
    Lead,
    Message,
    Quote,
    User,
)
from sme_api.repositories import conversations as conv_repo  # noqa: E402
from sme_api.repositories import customers as cust_repo  # noqa: E402

NOW = datetime.now(timezone.utc)

CUSTOMERS = [
    ("Fatima Al Marzooqi", "+971501234567", "fatima@example.ae", "Dubai Marina"),
    ("Omar Khaled", "+971502345678", "omar@example.ae", "JLT"),
    ("Priya Nair", "+971503456789", "priya@example.ae", "Business Bay"),
    ("Ahmed Saleh", "+971504567890", None, "Downtown"),
    ("Sara Ibrahim", "+971505678901", "sara@example.ae", "Palm Jumeirah"),
    ("Daniel Okafor", "+971506789012", "daniel@example.ae", "JVC"),
    ("Layla Hassan", "+971507890123", None, "Dubai Hills"),
    ("Wei Chen", "+971508901234", "wei@example.ae", "Marina"),
    ("Noor Abdullah", "+971509012345", "noor@example.ae", "Arabian Ranches"),
    ("James Carter", "+971501112233", "james@example.ae", "Dubai Marina"),
]

SOURCES = ["property_finder", "instagram", "referral", "google_ads", "walk_in"]
BUDGETS = ["50k-150k", "150k-500k", "500k-2m", ">2m", "unspecified"]
TEMPS = ["hot", "warm", "cold"]

OPENERS = [
    "Hi, looking for a 2BR in Marina under 150k per year.",
    "Is the JLT 1-bed still available?",
    "Can you send me a quote for the Business Bay unit?",
    "I want to book a viewing this weekend.",
    "What's your commission on a 2m AED purchase?",
]


async def main() -> None:
    sm = get_sessionmaker()
    async with sm() as s:
        # Wipe (CASCADE handles FKs). Order doesn't matter with CASCADE.
        await s.execute(
            text(
                "TRUNCATE customers, conversations, messages, leads, quotes, "
                "followups, escalation_events, tool_call_logs, agent_turns, "
                "audit_logs, users RESTART IDENTITY CASCADE"
            )
        )

        owner = User(email="reem@brokerage.ae", name="Reem (Owner)", role="owner")
        agent_user = User(email="ahmed@brokerage.ae", name="Ahmed (Agent)", role="agent")
        s.add_all([owner, agent_user])
        await s.flush()

        customers: list[Customer] = []
        for name, phone, email, area in CUSTOMERS:
            c = Customer(phone=phone, name=name, email=email, preferred_area=area)
            s.add(c)
            customers.append(c)
        await s.flush()

        # 20 conversations (2 per customer), 30+ messages, ~8 leads.
        msg_count = 0
        for i in range(20):
            cust = customers[i % len(customers)]
            created = NOW - timedelta(hours=(20 - i) * 3)
            replied = created + timedelta(seconds=25 + (i % 4) * 10)
            conv = Conversation(
                customer_id=cust.id,
                channel="web",
                status="agent" if i % 5 else "paused_for_human",
                first_response_at=replied if i % 3 else None,
                last_message_at=replied,
                created_at=created,
                summary=None,
            )
            s.add(conv)
            await s.flush()

            opener = OPENERS[i % len(OPENERS)]
            s.add(
                Message(
                    conversation_id=conv.id,
                    direction="inbound",
                    sender_role="customer",
                    content=opener,
                    created_at=created,
                )
            )
            msg_count += 1
            if i % 3:
                s.add(
                    Message(
                        conversation_id=conv.id,
                        direction="outbound",
                        sender_role="agent",
                        content="Thanks! Could you share your budget and preferred area?",
                        created_at=replied,
                    )
                )
                msg_count += 1

            # Roughly 40% of conversations produce a qualified lead.
            if i % 5 in (0, 2):
                lead = Lead(
                    customer_id=cust.id,
                    conversation_id=conv.id,
                    intent="rent" if i % 2 else "buy",
                    budget_band=BUDGETS[i % len(BUDGETS)],
                    urgency="this_week" if i % 2 else "exploring",
                    source=SOURCES[i % len(SOURCES)],
                    temperature=TEMPS[i % len(TEMPS)],
                    qualification_score=Decimal("0.8") if i % 2 else Decimal("0.5"),
                    status="open",
                    assigned_to=agent_user.id if i % 2 else None,
                    created_at=created,
                )
                s.add(lead)

        await s.flush()

        # One pending-approval quote (drives the "pending approvals" tile).
        first_lead = (
            await s.execute(text("SELECT id, customer_id, conversation_id FROM leads LIMIT 1"))
        ).first()
        if first_lead:
            s.add(
                Quote(
                    conversation_id=first_lead.conversation_id,
                    customer_id=first_lead.customer_id,
                    lead_id=first_lead.id,
                    line_items=[
                        {
                            "sku": "MAR-2BR-A",
                            "description": "2BR Marina annual rent",
                            "unit_price_aed": "145000.00",
                            "quantity": 1,
                        }
                    ],
                    subtotal_aed=Decimal("145000.00"),
                    discount_pct=Decimal("8.00"),
                    discount_aed=Decimal("11600.00"),
                    total_aed=Decimal("133400.00"),
                    status="pending_approval",
                    approval_reason="discount_exceeds_policy",
                    valid_until=date.today() + timedelta(days=7),
                )
            )

        # A couple of open escalations.
        convs = (await s.execute(text("SELECT id FROM conversations LIMIT 2"))).fetchall()
        for row in convs:
            s.add(
                EscalationEvent(
                    conversation_id=row.id,
                    reason_code="complaint",
                    summary="Customer unhappy with response time on a Marina enquiry.",
                    urgency="high",
                    status="open",
                )
            )

        await s.commit()

    # ── Flagship conversation: driven through the REAL agent loop ──────────
    # Everything above is static fixture data. This one conversation runs the
    # actual LangGraph agent on the mock LLM, so it carries a genuine persisted
    # per-node trace (agent_turns) — the console shows it as a *live* trace, not
    # a reconstruction. It produces a real lead + a real discount quote held for
    # approval, making it the headline inbox item.
    async with sm() as s:
        flagship = await cust_repo.upsert_by_phone(
            s, phone="+971500009000", name="Mariam Yousef"
        )
        flagship.preferred_area = "Dubai Marina"
        conv = await conv_repo.create(s, customer_id=flagship.id, channel="web")
        flagship_conv_id = conv.id
        await s.commit()

    for msg in (
        "Hi, looking to rent a 2BR in Marina under 150k per year",
        "My name is Mariam Yousef",
        "Can I get a quote for the Marina unit with a discount?",
    ):
        await run_agent_turn(flagship_conv_id, msg)

    print(
        f"Seeded: {len(CUSTOMERS)} customers, 20 conversations, "
        f"{msg_count} messages, plus leads, escalations and 1 quote — "
        "and 1 flagship conversation with a real persisted agent trace."
    )


if __name__ == "__main__":
    asyncio.run(main())
