"""Seed the policy/pricing knowledge base for a Dubai real-estate brokerage.

Run from repo root:  make seed-kb
(or PYTHONPATH=apps/api/src .venv/bin/python apps/api/scripts/seed_kb.py)
Re-running replaces the KB. Documents live in sme_api.services.seeding.KB_DOCS.
"""

from __future__ import annotations

import asyncio

from sme_api.db.base import get_sessionmaker
from sme_api.services.kb_ingest import ingest
from sme_api.services.seeding import KB_DOCS


async def main() -> None:
    sm = get_sessionmaker()
    async with sm() as s:
        n = await ingest(s, KB_DOCS, replace=True)
        await s.commit()
    print(f"Ingested {n} KB chunks across {len({d.namespace for d in KB_DOCS})} namespaces.")


if __name__ == "__main__":
    asyncio.run(main())
