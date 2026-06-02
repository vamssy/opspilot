"""Deterministic mock LLM — the default provider (PRD: runnable with no API key).

For the `plan` step the mock reads a CONTEXT json block from the system prompt
(conversation/customer ids, phone, whether a lead exists, known fields) and the
conversation history, then emits a schema-valid `AgentTurn` with appropriate tool
calls. It uses regex extraction rather than reasoning — enough to exercise every
code path and drive a coherent demo. Swap to the Anthropic provider for real
reasoning over the identical prompt.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sme_schemas import ProposedTurn, ToolInvocation

from .base import LLMClient, LLMMessage, LLMUsage

# ── extraction helpers ────────────────────────────────────────────────────────

_AREAS = {
    "marina": "Dubai Marina",
    "dubai marina": "Dubai Marina",
    "jlt": "JLT",
    "business bay": "Business Bay",
    "downtown": "Downtown",
    "palm": "Palm Jumeirah",
    "palm jumeirah": "Palm Jumeirah",
    "jvc": "JVC",
    "dubai hills": "Dubai Hills",
    "arabian ranches": "Arabian Ranches",
}

# Restricted, case-insensitive name triggers. We avoid "i'm"/"i am" because
# "I'm looking for…" would capture "looking". A stopword guard rejects the rest.
_NAME_RE = re.compile(
    r"(?:my name is|name'?s|call me|i am called|this is)\s+([A-Za-z]+(?:\s[A-Z][a-zA-Z]+)?)",
    re.I,
)
_NAME_STOPWORDS = {
    "great",
    "awesome",
    "perfect",
    "fine",
    "good",
    "ok",
    "okay",
    "cool",
    "nice",
    "the",
    "a",
    "my",
    "for",
    "regarding",
    "about",
    "still",
    "just",
    "looking",
}
_BUDGET_RE = re.compile(r"(\d[\d,\.]*)\s*(k|m|million|thousand)?", re.I)


def _approx_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _grounded_reply(kb: list[dict], query: str) -> str:
    """Answer from the top KB snippet by picking the sentence(s) most relevant to
    the question (term overlap) plus the following sentence, so a Q&A pair stays
    together. Prices/policies come verbatim from the KB — never invented."""
    text = kb[0]["text"].replace("\n\n", " ").strip()
    sentences = [s.strip() for s in re.split(r"(?<=[.?!])\s+", text) if s.strip()]
    if not sentences:
        return text
    q_tokens = set(_TOKEN_RE.findall(query.lower())) - _STOPWORDS

    def overlap(s: str) -> int:
        return len((set(_TOKEN_RE.findall(s.lower())) - _STOPWORDS) & q_tokens)

    best = max(range(len(sentences)), key=lambda i: overlap(sentences[i]))
    return " ".join(sentences[best : best + 2]).strip()


_TOKEN_RE = re.compile(r"[a-z0-9%,]+")
_STOPWORDS = {
    "i", "a", "an", "the", "to", "do", "of", "for", "and", "you", "is", "are",
    "in", "on", "my", "me", "be", "how", "much", "with", "can", "need", "want",
}


def _extract_area(text: str) -> str | None:
    low = text.lower()
    for key, canon in _AREAS.items():
        if re.search(rf"\b{re.escape(key)}\b", low):
            return canon
    return None


def _extract_name(text: str) -> str | None:
    m = _NAME_RE.search(text)
    if not m:
        return None
    name = m.group(1).strip()
    if name.split()[0].lower() in _NAME_STOPWORDS:
        return None
    return name.title()


def _extract_budget_band(text: str) -> str | None:
    # Look for an amount with a k/m suffix to avoid matching "2BR" etc.
    for num, suffix in re.findall(r"(\d[\d,\.]*)\s*(k|m|million|thousand)", text.lower()):
        try:
            val = float(num.replace(",", ""))
        except ValueError:
            continue
        if suffix in ("m", "million"):
            val *= 1_000_000
        elif suffix in ("k", "thousand"):
            val *= 1_000
        if val < 50_000:
            return "<50k"
        if val < 150_000:
            return "50k-150k"
        if val < 500_000:
            return "150k-500k"
        if val <= 2_000_000:
            return "500k-2m"
        return ">2m"
    return None


def _lead_intent(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ("rent", "lease", "tenant", "per year", "annually")):
        return "rent"
    if any(w in low for w in ("buy", "purchase", "own", "mortgage")):
        return "buy"
    if any(w in low for w in ("book", "viewing", "appointment")):
        return "book"
    if any(w in low for w in ("quote", "price", "cost")):
        return "quote"
    return "other"


def _urgency(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ("asap", "immediately", "urgent", "today", "this weekend")):
        return "immediate"
    if any(w in low for w in ("this week", "soon")):
        return "this_week"
    if any(w in low for w in ("just looking", "browsing", "exploring", "no rush")):
        return "exploring"
    return "this_month"


_TEMP = {"immediate": "hot", "this_week": "hot", "this_month": "warm", "exploring": "cold"}

# Tiny demo price map (real catalogue arrives with the KB in Sprint 5).
_PRICE_BY_AREA = {
    "Dubai Marina": ("MAR-2BR", "2BR Dubai Marina, annual rent", "145000.00"),
    "JLT": ("JLT-1BR", "1BR JLT, annual rent", "85000.00"),
    "Business Bay": ("BB-2BR", "2BR Business Bay, annual rent", "120000.00"),
    "Downtown": ("DT-1BR", "1BR Downtown, annual rent", "110000.00"),
}


class MockLLMClient(LLMClient):
    name = "mock"

    async def generate_structured(self, *, system, messages, response_model):
        usage = LLMUsage(
            input_tokens=_approx_tokens(system) + sum(_approx_tokens(m.content) for m in messages),
            output_tokens=60,
        )
        if response_model is ProposedTurn:
            return self._plan(system, messages), usage  # type: ignore[return-value]
        try:
            return response_model(), usage  # type: ignore[call-arg]
        except Exception as exc:  # pragma: no cover
            raise NotImplementedError(
                f"MockLLMClient has no canned response for {response_model.__name__}"
            ) from exc

    async def generate_text(self, *, system, messages):
        last = messages[-1].content if messages else ""
        usage = LLMUsage(input_tokens=_approx_tokens(last), output_tokens=12)
        return ("Thanks for your message — a team member will follow up shortly.", usage)

    # ── planning ─────────────────────────────────────────────────────────────

    def _plan(self, system: str, messages: list[LLMMessage]) -> ProposedTurn:
        ctx = _parse_context(system)
        conv_id = UUID(ctx["conversation_id"]) if ctx.get("conversation_id") else uuid4()
        customer_id = ctx.get("customer_id")
        phone = ctx.get("customer_phone", "+971500000000")
        lead_exists = bool(ctx.get("lead_exists"))
        known = ctx.get("known", {})

        user_msgs = [m.content for m in messages if m.role == "user"]
        last = user_msgs[-1] if user_msgs else ""
        full = " ".join(user_msgs)
        low = last.lower()

        # Opt-out / spam (normally caught before planning).
        if re.search(r"\b(stop|unsubscribe|opt[\s-]?out)\b", low):
            return self._turn(
                "opt_out",
                0.95,
                [],
                "You've been unsubscribed. We won't message you again.",
                known,
            )
        if any(w in low for w in ("complaint", "angry", "terrible", "refund", "awful")):
            return self._turn(
                "complaint",
                0.5,
                [],
                "I'm sorry to hear that — let me bring in a colleague to help.",
                known,
            )

        name = _extract_name(full) or known.get("name")
        area = _extract_area(full) or known.get("preferred_area")
        budget = _extract_budget_band(full) or known.get("budget_band")
        intent = _lead_intent(full)
        urgency = _urgency(full)

        tool_calls: list[ToolInvocation] = []

        # Persist a newly-learned preferred area.
        if area and area != known.get("preferred_area") and customer_id:
            tool_calls.append(
                ToolInvocation(
                    tool_name="update_customer",
                    arguments={"customer_id": customer_id, "fields": {"preferred_area": area}},
                    rationale="Customer stated their preferred area; saving it to their record.",
                )
            )

        top_intent = "booking" if intent == "book" else "enquiry"
        qual = {
            "name": "confirmed" if name else "missing",
            "budget_band": "confirmed" if budget else "missing",
            "preferred_area": "confirmed" if area else "missing",
            "intent": "confirmed" if intent != "other" else "missing",
        }

        # Grounded answer to a policy / fees / availability question — uses ONLY
        # the retrieved KB snippets (no invented prices). Quote requests fall
        # through to draft_quote below.
        kb = ctx.get("kb") or []
        info_q = any(
            w in low
            for w in (
                "commission", "fee", "deposit", "policy", "hour", "visa", "document",
                "cheque", "vat", "ejari", "available", "availab", "register", "rules",
                "what is", "what's", "do you", "can i", "how do",
            )
        )
        # A quote needs a specific unit we have a price for; otherwise a
        # "how much / price" question is a general pricing/policy question → ground it.
        wants_quote = (
            any(w in low for w in ("quote", "price", "cost", "how much"))
            and area in _PRICE_BY_AREA
        )
        if info_q and not wants_quote and kb:
            return self._turn(top_intent, 0.85, tool_calls, _grounded_reply(kb, last), qual)

        # Pricing/quote request.
        if wants_quote and area in _PRICE_BY_AREA and customer_id:
            sku, desc, price = _PRICE_BY_AREA[area]
            discount = 10.0 if "discount" in low else 0.0  # >5% → triggers approval
            tool_calls.append(
                ToolInvocation(
                    tool_name="draft_quote",
                    arguments={
                        "conversation_id": str(conv_id),
                        "customer_id": customer_id,
                        "line_items": [
                            {
                                "sku": sku,
                                "description": desc,
                                "unit_price_aed": price,
                                "quantity": 1,
                            }
                        ],
                        "discount_pct": discount,
                        "validity_days": 7,
                    },
                    rationale="Customer asked for pricing on a specific unit; drafting a quote.",
                )
            )

        # Create the lead once we have the qualifying fields.
        created_lead = False
        if not lead_exists and name and budget and intent != "other" and customer_id:
            tool_calls.append(
                ToolInvocation(
                    tool_name="create_lead",
                    arguments={
                        "conversation_id": str(conv_id),
                        "customer_name": name,
                        "phone": phone,
                        "intent": intent if intent != "quote" else "rent",
                        "budget_band": budget,
                        "urgency": urgency,
                        "source": "property_finder",
                        "notes": f"Interested in {area or 'a property'}.",
                        "temperature": _TEMP[urgency],
                    },
                    rationale="All required fields gathered; persisting the qualified lead.",
                )
            )
            created_lead = True

        reply = self._compose_reply(created_lead, wants_quote, name, area, budget)
        return self._turn(top_intent, 0.9, tool_calls, reply, qual)

    @staticmethod
    def _compose_reply(created, wants_quote, name, area, budget) -> str:
        if wants_quote:
            return (
                "I've prepared a draft quote for you — our team will review and confirm it shortly."
            )
        if created:
            who = f"Thanks {name}! " if name else "Thanks! "
            place = area or "your preferred area"
            return (
                f"{who}I've logged your interest in {place}"
                f"{f' around {budget}' if budget else ''}. "
                "One of our agents will reach out shortly."
            )
        if not name:
            return "Great — could I get your name so an agent can follow up?"
        if not budget:
            return "Happy to help! What's your budget range?"
        return "Thanks! Could you tell me which area you're interested in?"

    @staticmethod
    def _turn(intent, confidence, tool_calls, reply, qual) -> ProposedTurn:
        return ProposedTurn(
            intent=intent,
            confidence=confidence,
            tool_calls=tool_calls,
            customer_reply=reply,
            escalate=False,  # the deterministic guard layer decides escalation
            escalation_reason=None,
            qualification_state=qual,
        )


def _parse_context(system: str) -> dict:
    m = re.search(r"CONTEXT:\s*(\{.*\})", system, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return {}


# Re-exported so callers can build a future timestamp for follow-ups in tests.
def _tomorrow() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=1)
