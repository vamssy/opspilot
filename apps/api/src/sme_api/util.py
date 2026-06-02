"""Small shared helpers."""

from __future__ import annotations

import re

# A phone is either an international number (leading +) or a 9–15 digit run.
# This deliberately does NOT match dashed dates like 2026-06-02 (≤4 contiguous digits).
_PHONE_RE = re.compile(r"\+\d[\d\s\-]{6,}\d|\b\d{9,15}\b")
_EMAIL_RE = re.compile(r"([\w.+-])[\w.+-]*@([\w-]+\.[\w.-]+)")


def mask_pii(text: str) -> str:
    """Mask phone numbers (keep last 4 digits) and emails (keep first char +
    domain) for logs (PRD §6.3). Full PII stays in the DB for the dashboard."""

    def _mask_phone(m: re.Match) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        return "***" + digits[-4:] if len(digits) >= 4 else "***"

    def _mask_email(m: re.Match) -> str:
        return f"{m.group(1)}***@{m.group(2)}"

    return _EMAIL_RE.sub(_mask_email, _PHONE_RE.sub(_mask_phone, text))


def normalize_phone(raw: str) -> str:
    """Normalise to E.164-ish, defaulting to the UAE country code (+971).

    Mirrors the validator on CreateLeadInput so customers created via the API and
    via the agent's create_lead tool land on identical phone keys (FR-CRM-2)."""
    v = re.sub(r"[^\d+]", "", raw)
    if not v.startswith("+"):
        v = "+971" + v.lstrip("0")
    return v
