"""Small shared helpers."""

from __future__ import annotations

import re


def normalize_phone(raw: str) -> str:
    """Normalise to E.164-ish, defaulting to the UAE country code (+971).

    Mirrors the validator on CreateLeadInput so customers created via the API and
    via the agent's create_lead tool land on identical phone keys (FR-CRM-2)."""
    v = re.sub(r"[^\d+]", "", raw)
    if not v.startswith("+"):
        v = "+971" + v.lstrip("0")
    return v
