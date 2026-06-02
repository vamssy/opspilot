"""Importable seeding used on a fresh deploy (SEED_ON_START) and by scripts.

Keeps the KB documents in one place and provides `seed_if_empty`, which seeds the
knowledge base + a little demo CRM data only when the database is empty — so a
recruiter opening the deployed link sees a populated dashboard.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_sessionmaker
from ..db.models import Conversation, Customer, Lead, Message
from ..logging import get_logger
from .kb_ingest import Document, ingest

log = get_logger("seeding")

KB_DOCS = [
    Document(
        namespace="policy",
        source="tenancy_policy.md",
        text=(
            "Tenancy and Ejari. All rental agreements are registered with Ejari as "
            "required by the Dubai Land Department (DLD). The standard lease term is "
            "12 months. Rent is typically paid in 1 to 4 cheques.\n\n"
            "Security deposit. A refundable security deposit of 5% of the annual rent "
            "is required for unfurnished units and 10% for furnished units. The deposit "
            "is returned within 30 days of move-out, less any damages.\n\n"
            "Agency commission. The agency commission for residential rentals is 5% of "
            "the annual rent (subject to 5% VAT). For property sales the commission is "
            "2% of the purchase price (subject to 5% VAT)."
        ),
    ),
    Document(
        namespace="policy",
        source="viewings_and_hours.md",
        text=(
            "Working hours. The office operates Monday to Saturday, 9:00 to 19:00 GST. "
            "The AI assistant responds 24/7; human agents follow up during working hours.\n\n"
            "Viewings. Viewings are by appointment, 7 days a week between 10:00 and 18:00. "
            "A valid Emirates ID or passport is required to view a unit.\n\n"
            "Discount policy. Agents may offer up to a 5% discount on advertised rent "
            "without approval. Any discount above 5%, or any deal above AED 50,000 total, "
            "requires owner approval before it is confirmed to the customer."
        ),
    ),
    Document(
        namespace="faq",
        source="faq.md",
        text=(
            "Do I need a deposit to reserve a unit? Yes, a reservation deposit equal to "
            "5% of the annual rent holds the unit for up to 5 days.\n\n"
            "Can non-residents rent or buy in Dubai? Yes. Non-residents can rent freely "
            "and can buy in designated freehold areas such as Dubai Marina and Downtown.\n\n"
            "What documents are required to rent? Passport copy, valid UAE visa or entry "
            "stamp, Emirates ID if resident, and post-dated cheques for the rent."
        ),
    ),
    Document(
        namespace="pricing",
        source="fees_catalogue.md",
        text=(
            "Standard fees. Ejari registration fee: AED 220. Agency fee (rentals): 5% of "
            "annual rent. Agency fee (sales): 2% of purchase price. DLD transfer fee for "
            "purchases: 4% of the purchase price. All fees are subject to 5% VAT."
        ),
    ),
    Document(
        namespace="inventory",
        source="listings.md",
        text=(
            "Dubai Marina, 2-bedroom apartment (ref MAR-2BR): annual rent AED 145,000. "
            "Marina view, 1,250 sqft, unfurnished. Available now.\n\n"
            "JLT, 1-bedroom apartment (ref JLT-1BR): annual rent AED 85,000. Lake view, "
            "780 sqft, semi-furnished.\n\n"
            "Business Bay, 2-bedroom apartment (ref BB-2BR): annual rent AED 120,000. "
            "Canal view, 1,100 sqft, unfurnished.\n\n"
            "Downtown, 1-bedroom apartment (ref DT-1BR): annual rent AED 110,000. Burj "
            "Khalifa view, 720 sqft, furnished."
        ),
    ),
]

_DEMO = [
    ("Fatima Al Marzooqi", "+971501234567", "Dubai Marina", "rent", "50k-150k", "hot"),
    ("Omar Khaled", "+971502345678", "JLT", "rent", "50k-150k", "warm"),
    ("Priya Nair", "+971503456789", "Business Bay", "buy", "500k-2m", "cold"),
]


async def seed_demo(session: AsyncSession) -> None:
    now = datetime.now(timezone.utc)
    for i, (name, phone, area, intent, band, temp) in enumerate(_DEMO):
        cust = Customer(phone=phone, name=name, preferred_area=area)
        session.add(cust)
        await session.flush()
        conv = Conversation(
            customer_id=cust.id,
            channel="web",
            status="agent",
            first_response_at=now - timedelta(hours=i, minutes=-1),
            last_message_at=now - timedelta(hours=i),
            created_at=now - timedelta(hours=i, minutes=2),
        )
        session.add(conv)
        await session.flush()
        session.add(
            Message(
                conversation_id=conv.id,
                direction="inbound",
                sender_role="customer",
                content=f"Hi, interested in a {intent} in {area}.",
                created_at=conv.created_at,
            )
        )
        session.add(
            Lead(
                customer_id=cust.id,
                conversation_id=conv.id,
                intent=intent,
                budget_band=band,
                urgency="this_week",
                source="property_finder",
                temperature=temp,
                qualification_score=Decimal("0.8"),
                status="open",
            )
        )
    await session.flush()


async def seed_if_empty() -> bool:
    """Seed KB + demo data only if the DB has no customers. Returns True if seeded."""
    sm = get_sessionmaker()
    async with sm() as s:
        count = await s.scalar(select(func.count()).select_from(Customer))
        if count:
            return False
        await seed_demo(s)
        await ingest(s, KB_DOCS, replace=True)
        await s.commit()
    log.info("seed.completed")
    return True
