"""Seed the policy/pricing knowledge base for a Dubai real-estate brokerage.

Run from repo root:  PYTHONPATH=apps/api/src .venv/bin/python apps/api/scripts/seed_kb.py
(or `make seed-kb`). Re-running replaces the KB.
"""

from __future__ import annotations

import asyncio

from sme_api.db.base import get_sessionmaker
from sme_api.services.kb_ingest import Document, ingest

DOCS = [
    Document(
        namespace="policy",
        source="tenancy_policy.md",
        text=(
            "Tenancy and Ejari. All rental agreements are registered with Ejari as "
            "required by the Dubai Land Department (DLD). The standard lease term is "
            "12 months. Rent is typically paid in 1 to 4 cheques; fewer cheques may "
            "secure a better rate.\n\n"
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
            "The AI assistant responds 24/7; human agents follow up during working "
            "hours.\n\n"
            "Viewings. Viewings are by appointment and are available 7 days a week "
            "between 10:00 and 18:00. Same-day viewings are subject to availability. A "
            "valid Emirates ID or passport is required to view a unit.\n\n"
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
            "5% of the annual rent holds the unit for up to 5 days while paperwork is "
            "prepared.\n\n"
            "Can non-residents rent or buy in Dubai? Yes. Non-residents can rent freely "
            "and can buy in designated freehold areas such as Dubai Marina, Downtown, "
            "JLT, Business Bay, and Palm Jumeirah.\n\n"
            "What documents are required to rent? Passport copy, valid UAE visa or entry "
            "stamp, Emirates ID (if resident), and post-dated cheques for the rent."
        ),
    ),
    Document(
        namespace="pricing",
        source="fees_catalogue.md",
        text=(
            "Standard fees. Ejari registration fee: AED 220. Agency fee (rentals): 5% of "
            "annual rent. Agency fee (sales): 2% of purchase price. DLD transfer fee for "
            "purchases: 4% of the purchase price.\n\n"
            "Property management (optional): 5% of annual rent per year. Move-in "
            "permit (for apartment buildings): AED 500 to AED 2,000 depending on the "
            "community. All fees are subject to 5% VAT where applicable."
        ),
    ),
    Document(
        namespace="inventory",
        source="listings.md",
        text=(
            "Dubai Marina, 2-bedroom apartment (ref MAR-2BR): annual rent AED 145,000. "
            "Marina view, 1,250 sqft, unfurnished, chiller free. Available now.\n\n"
            "JLT, 1-bedroom apartment (ref JLT-1BR): annual rent AED 85,000. Lake view, "
            "780 sqft, semi-furnished. Available now.\n\n"
            "Business Bay, 2-bedroom apartment (ref BB-2BR): annual rent AED 120,000. "
            "Canal view, 1,100 sqft, unfurnished.\n\n"
            "Downtown, 1-bedroom apartment (ref DT-1BR): annual rent AED 110,000. Burj "
            "Khalifa view, 720 sqft, furnished.\n\n"
            "Palm Jumeirah, 3-bedroom villa (ref PALM-3BR): annual rent AED 480,000. "
            "Private beach access, 3,500 sqft, furnished."
        ),
    ),
]


async def main() -> None:
    sm = get_sessionmaker()
    async with sm() as s:
        n = await ingest(s, DOCS, replace=True)
        await s.commit()
    print(f"Ingested {n} KB chunks across {len({d.namespace for d in DOCS})} namespaces.")


if __name__ == "__main__":
    asyncio.run(main())
