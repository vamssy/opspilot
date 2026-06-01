# SME AI Operations Agent — Product Requirements Document

**Document version:** 1.0
**Status:** Draft for engineering review
**Target market:** UAE / Dubai SMEs (agencies, clinics, real-estate brokerages, tourism operators, service businesses)
**Last updated:** June 2026

---

## 1. Executive Summary

### Problem Statement

UAE SMEs run customer operations on WhatsApp. A typical Dubai brokerage, clinic, or tour operator handles 80–400 inbound messages per day across English, Arabic, Hindi, and Urdu, but the supporting workflow is manual: a junior sales executive reads each thread, copies fields into a spreadsheet or Zoho/HubSpot CRM, drafts a quote in Word, sends it back through WhatsApp Web, and sets a calendar reminder for follow-up. The result is well documented across the segment:

- **Lead leakage.** 30–50% of WhatsApp leads receive no response within 4 hours; in real estate and tourism the conversion drop-off after the first hour is severe.
- **Operator overhead.** Sales staff spend an estimated 60–70% of their time on administrative copy-paste between WhatsApp, the CRM, and quote templates rather than on selling.
- **Inconsistent qualification.** Lead scoring is implicit and varies per agent, so pipeline data is noisy and forecasts are unreliable.
- **Compliance and audit risk.** Customer PII flows through personal WhatsApp accounts with no centralised log, conflicting with both internal governance and emerging UAE PDPL expectations.
- **Cost of bilingual coverage.** Maintaining 24/7 Arabic/English coverage requires shift staffing that most SMEs cannot afford.

Existing solutions fail for this segment. Enterprise CRMs (Salesforce, HubSpot Enterprise) are priced and configured for organisations 10× larger. Off-the-shelf chatbots (Manychat, Tidio) handle scripted FAQ but cannot reason over policy documents, draft a bespoke quote, or know when to escalate. Generic LLM wrappers lack the tool-calling, guardrails, and CRM integration needed to be trusted with revenue-bearing actions.

### Solution Overview

The SME AI Operations Agent is a WhatsApp-native AI agent backed by a lightweight CRM. The agent autonomously handles inbound customer conversations: it qualifies leads, persists structured records, retrieves answers from a policy and pricing knowledge base, drafts quotations, schedules follow-ups, and dispatches notifications. Risky actions — discounts above a threshold, refunds, contract sends, after-hours commitments — are routed through a human-in-the-loop (HITL) approval queue before execution.

The agent is built on a tool-calling architecture: the LLM does not freely generate side effects, it requests typed tool invocations that the orchestrator validates, executes, and feeds back. Every tool call, every state transition, and every escalation is logged with a trace ID, making the system replayable and evaluable.

### Value Proposition

| For | Value delivered |
|---|---|
| Business owner | 24/7 first response on WhatsApp, fully auditable CRM, weekend coverage without weekend staffing. |
| Sales agent | Pre-qualified leads with structured fields, draft quotes ready to review, follow-up queue auto-populated. |
| Customer | Sub-30-second first response, consistent answers, bilingual (English/Arabic v2). |
| Operations lead | Replayable conversation traces, tool-call success metrics, weekly evals against a fixed test set. |

### Why This Project Stands Out (Portfolio Context)

This is not a chatbot. It demonstrates the production-grade primitives that distinguish an AI Engineer from a prompt engineer:

1. **Tool calling with typed schemas.** Every action the agent takes is a Pydantic-validated function invocation, not free-form text. Errors are caught at the schema layer, not at runtime.
2. **Human-in-the-loop design.** The agent has an explicit policy for when to act and when to escalate, expressed as a state-machine guard rather than a prompt instruction.
3. **Structured outputs throughout.** Lead qualifications, quote drafts, and escalation decisions all serialise to JSON schemas, enabling deterministic downstream handling.
4. **Evaluation framework.** Tool-call success rate, escalation precision/recall, and simulated CSAT are measured against a fixed eval set on every prompt change.
5. **Observability.** Langfuse traces every conversation end-to-end; replays are one-click.

### Success Definition

A v1 release is successful when the system handles a 500-message benchmark conversation set with ≥92% tool-call success rate, ≥85% escalation precision, p95 first-token latency under 2.5 seconds, and a simulated CSAT (LLM-judge against a rubric) of ≥4.0/5.0 — while running end-to-end against a real WhatsApp-style interface with a fully populated CRM dashboard and replayable traces.

---

## 2. Goals & Non-Goals

### Business Goals

| ID | Goal | Success Metric |
|---|---|---|
| BG-1 | Reduce manual first-response time for inbound WhatsApp leads | p95 time from inbound message to first agent reply ≤ 60 seconds in benchmark runs |
| BG-2 | Increase structured lead capture rate vs manual baseline | ≥ 95% of qualified conversations produce a complete `Lead` record (name, contact, intent, budget band, source) |
| BG-3 | Reduce sales-agent admin load | ≥ 70% of conversations resolved without human touch in the benchmark set |
| BG-4 | Maintain trust on high-stakes actions | 100% of discount-above-threshold, refund, and contract-send actions routed through HITL approval |
| BG-5 | Deliver a demoable product within the BITS PS-II / portfolio window | Working hosted demo with seeded data, replayable traces, and a public dashboard by Sprint 7 |

### Technical Goals

| ID | Goal | Success Metric |
|---|---|---|
| TG-1 | Reliable tool calling | ≥ 92% tool-call success rate on the eval set (valid schema, valid arguments, action completed) |
| TG-2 | Low-latency interaction | p50 first-token latency ≤ 1.2 s, p95 ≤ 2.5 s under 50 concurrent conversations |
| TG-3 | Replayable agent state | 100% of conversations replayable from `ToolCallLog` and `Message` tables alone |
| TG-4 | Strong escalation discipline | Escalation precision ≥ 85%, recall ≥ 90% against labelled eval set |
| TG-5 | Token cost containment | Median conversation cost ≤ $0.04 in LLM tokens at v1 model selection |

### Non-Goals (Out of Scope for v1)

- **Production WhatsApp Business API integration.** v1 uses a Twilio Sandbox or in-app WhatsApp-style web UI; full Meta WABA onboarding and template approval is v2.
- **Voice calls.** Voice note transcription is a v2 stretch feature.
- **Native Arabic generation.** v1 is English-only; Arabic is a v2 stretch feature.
- **Payments.** The agent drafts quotes; it does not collect payment. Payment links are out of scope.
- **Multi-tenant onboarding flow.** v1 is single-tenant or hard-coded per deployment. SaaS onboarding (signup, billing, isolation) is v2.
- **Mobile native apps.** The operator dashboard is web-only.
- **CRM migration tooling.** v1 ships its own CRM schema; import from Zoho/HubSpot is v2.

---

## 3. User Personas & User Stories

### Persona 1 — Reem, SME Business Owner

**Background.** Reem, 38, owns a five-person boutique real-estate brokerage in JLT. She handles WhatsApp inquiries herself in the evenings and on weekends because two of her agents are off-hours.

**Goals.** Stop losing leads at night. Have a clean CRM she can review on Sunday morning. Trust that nothing embarrassing or off-policy goes out under her brand.

**Pain points.** She has tried two off-the-shelf chatbots; both produced generic answers and could not draft a quote against her inventory. She refuses to grant any tool full discounting authority.

**User Stories.**
- As an owner, I want every inbound WhatsApp lead to receive a contextual reply within one minute, so that I stop losing weekend leads to competitors.
- As an owner, I want the agent to never offer a discount greater than 5% without my approval, so that my margins are protected.
- As an owner, I want a single dashboard showing today's conversations, leads, and pending approvals, so that my Sunday review takes 15 minutes rather than two hours.
- As an owner, I want to replay any conversation end-to-end, so that I can audit what the agent said and why.
- As an owner, I want every quote drafted by the agent to be marked "Draft — awaiting your review" until I approve it, so that the customer never receives unvetted pricing.

### Persona 2 — Ahmed, Sales Agent

**Background.** Ahmed, 27, is one of Reem's brokers. He works the listings, does viewings, and closes deals. He hates data entry and currently maintains his pipeline in a personal spreadsheet rather than the company CRM.

**Goals.** Show up to work with a clean queue of qualified leads. Skip the qualification small-talk. Spend his time on viewings and closes.

**Pain points.** Existing CRMs require him to type structured data he already typed into WhatsApp. He distrusts automation because he has been burned by bots that misquote.

**User Stories.**
- As a sales agent, I want each lead to arrive with a populated record (budget, area, bed count, intent), so that I can call the customer prepared.
- As a sales agent, I want the agent to flag any lead it could not fully qualify, so that I know which conversations need a human touch.
- As a sales agent, I want to approve or edit a drafted quote with one tap before it sends, so that I retain control without retyping.
- As a sales agent, I want follow-up reminders scheduled automatically when a lead goes cold, so that I do not have to maintain a separate reminder list.
- As a sales agent, I want to take over a conversation mid-thread when I see it on the dashboard, so that I can intervene without confusing the customer.

### Persona 3 — Fatima, End Customer

**Background.** Fatima, 32, is browsing two-bedroom apartments in Dubai Marina. She has WhatsApped four brokerages on Property Finder.

**Goals.** Get clear, accurate answers fast. Avoid being spammed. Avoid feeling like she is talking to a bot.

**Pain points.** Generic auto-replies that ignore her question. Long waits over the weekend. Inconsistent pricing.

**User Stories.**
- As a customer, I want a clear, accurate first response within a minute, so that I can compare brokerages efficiently.
- As a customer, I want the agent to remember what I said earlier in the conversation, so that I do not have to repeat my budget three times.
- As a customer, I want to be told when a human will follow up, so that I know what to expect.
- As a customer, I want a quote that reflects the actual unit I asked about, not a generic price list, so that I can make a decision.
- As a customer, I want to opt out of further messages with a single phrase, so that I am not spammed if I lose interest.

### Persona 4 — Operations Lead (Internal)

**Background.** The person on Reem's team who maintains the agent's prompts, policies, and pricing knowledge base.

**Goals.** Make safe prompt changes. Catch regressions before they ship.

**User Stories.**
- As an ops lead, I want to run the eval suite against any prompt change before deploying, so that I never ship a regression.
- As an ops lead, I want to see token cost per conversation, so that I can manage the unit economics.
- As an ops lead, I want labelled examples of escalation decisions, so that I can tune the escalation policy.

---

## 4. Functional Requirements

### 4.1 Chat Interface (WhatsApp-Style UI)

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-CHAT-1 | Customer-facing chat surface visually consistent with WhatsApp (green header, bubble layout, timestamps, read receipts) | P0 | Pixel-comparable to WhatsApp Web at 1280×800; accessible WCAG AA |
| FR-CHAT-2 | Persistent conversation state per customer phone number | P0 | Reload preserves last 50 messages; new messages append in real time via WebSocket |
| FR-CHAT-3 | Typing indicator while agent is generating | P0 | Indicator appears within 300 ms of message send; clears on first streamed token |
| FR-CHAT-4 | Support for text, structured cards (quotes), and system notifications ("a human will follow up shortly") | P0 | Three message types render with distinct styling and are persisted as discriminated unions |
| FR-CHAT-5 | Customer opt-out keyword detection ("stop", "unsubscribe") | P1 | Conversation marked `opted_out`; agent ceases outbound messages immediately |

### 4.2 Lead Qualification Engine

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-LQ-1 | Extract qualification fields (name, contact, intent, budget band, urgency, source) from free-text conversation | P0 | ≥ 90% field-level accuracy on eval set |
| FR-LQ-2 | Maintain a per-conversation qualification state with fields marked `missing`, `inferred`, or `confirmed` | P0 | State persisted on every message; visible in dashboard |
| FR-LQ-3 | Ask follow-up questions only for fields needed to qualify, never more than two per turn | P0 | Eval check: average questions per qualification ≤ 4.5 |
| FR-LQ-4 | Score lead as Hot / Warm / Cold based on configurable rules + LLM judgment | P1 | Score persisted; explanation stored on `Lead.qualification_notes` |
| FR-LQ-5 | Detect intent classes: enquiry, booking, complaint, support, spam | P0 | F1 ≥ 0.88 on labelled intent set |

### 4.3 CRM Database Layer

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-CRM-1 | Persist Customer, Lead, Conversation, Message, Quote, FollowUp, EscalationEvent, ToolCallLog tables | P0 | Migrations apply cleanly; FK constraints enforced |
| FR-CRM-2 | Idempotent upserts keyed on phone number for Customer | P0 | Same phone never produces duplicate customer rows under concurrent inserts |
| FR-CRM-3 | Soft-delete on Lead (status field, no hard delete) | P0 | All Lead reads filter `deleted_at IS NULL` by default |
| FR-CRM-4 | Audit log: every write to Lead, Quote, Customer captured with actor (agent/human), timestamp, diff | P0 | Audit table populated within same transaction; not async |
| FR-CRM-5 | Row-level retention policy: PII fields purgeable on customer request | P1 | `customer.purge()` zeros PII fields and breaks join history without deleting analytic rows |

### 4.4 Tool / Function Calling Layer

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-TOOL-1 | All side-effecting agent actions expressed as typed tool calls with Pydantic schemas | P0 | No agent code path writes to DB outside a registered tool |
| FR-TOOL-2 | Tool registry with per-tool metadata (description, schema, requires_approval flag, rate limit) | P0 | Registry queryable at runtime; new tools registered via single decorator |
| FR-TOOL-3 | Tool input validation rejects malformed calls with structured error fed back to LLM | P0 | Eval set of 50 malformed calls all caught; LLM successfully retries 80%+ |
| FR-TOOL-4 | Tool execution traced with input, output, duration, error, trace ID | P0 | Every call appears in `ToolCallLog`; Langfuse trace contains parent-child relationship |
| FR-TOOL-5 | Tool timeout default 8s, configurable per tool | P0 | Timed-out tools return structured error; agent receives error in next turn |

### 4.5 Quotation Generator

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-QUOTE-1 | Draft quotes from a parameterised template seeded with vertical-specific fields | P0 | Quote renders to Markdown card and downloadable PDF |
| FR-QUOTE-2 | Pull line-item pricing from a price catalogue (CSV-seeded table) | P0 | No quote contains a price not present in the catalogue |
| FR-QUOTE-3 | Apply discount only within configured policy (default ≤ 5%); higher discounts require approval | P0 | Attempts above threshold trigger `handoff_to_human` with reason `discount_exceeds_policy` |
| FR-QUOTE-4 | Every quote enters `draft` status; human approval transitions to `sent` | P0 | Customer never sees `draft` quote; status transitions audited |
| FR-QUOTE-5 | Quote includes validity window (default 7 days) and a unique reference ID | P1 | Reference ID matches `Quote.id`; appears in customer card |

### 4.6 Follow-Up Scheduler

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-FU-1 | Schedule follow-up based on lead temperature: Hot=24h, Warm=72h, Cold=7d | P0 | Scheduling job persists to `FollowUp` table; APScheduler/Celery picks up at due time |
| FR-FU-2 | Cancel pending follow-ups when customer replies | P0 | New inbound message marks open follow-ups as `superseded` |
| FR-FU-3 | Follow-up dispatch uses templated message reviewed in policy | P0 | Template variables injected; output passes a profanity / off-topic check |
| FR-FU-4 | Respect customer's local timezone and DND window (default 21:00–08:00 GST) | P1 | Scheduled time shifted to next allowed window if out of band |

### 4.7 Email / WhatsApp Notification Simulation

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-NOTIF-1 | Simulated WhatsApp send writes to local inbox/outbox tables and to dashboard | P0 | No actual external calls; UI shows delivered/read states |
| FR-NOTIF-2 | Simulated email send produces a viewable HTML email in a "mailbox" view | P0 | Mailbox renders sent emails by recipient and timestamp |
| FR-NOTIF-3 | Notification dispatch idempotent on `(conversation_id, template_id, hash)` | P0 | Re-dispatch of same notification within 60 s is suppressed |

### 4.8 Human Escalation Workflow

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-ESC-1 | Agent invokes `handoff_to_human` with reason code and conversation summary | P0 | Escalation appears in dashboard within 2 s |
| FR-ESC-2 | Conversation enters `paused_for_human` state; agent ceases autonomous replies | P0 | No agent message sent while paused; customer receives a single "a human will follow up" notice |
| FR-ESC-3 | Human can resume by clicking "Return to agent" or typing a reply that auto-returns control | P0 | State transition logged in `EscalationEvent` |
| FR-ESC-4 | Approval queue for `requires_approval=true` tool calls | P0 | Tool execution blocked until approve/reject; reject feeds reason back to agent for retry |
| FR-ESC-5 | SLA timer on pending escalations; alert if open > configured threshold (default 30 min during work hours) | P1 | Alert visible on dashboard and via simulated email |

### 4.9 Conversation Dashboard & Agent Action Log

| ID | Description | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-DASH-1 | List view of conversations with filters (status, intent, owner, date) | P0 | Sub-300ms render for ≤ 200 rows |
| FR-DASH-2 | Detail view per conversation showing full message log, tool calls, escalations | P0 | Tool calls collapsible; trace ID copyable |
| FR-DASH-3 | Metrics tiles: today's leads, hot leads, pending approvals, avg first response, escalation count | P0 | Tiles refresh every 10s via polling or WebSocket |
| FR-DASH-4 | Replay view: scrub through a conversation tool-call by tool-call | P1 | Each step shows LLM input, output, tool invoked, state diff |
| FR-DASH-5 | Eval results view: latest metric run vs baseline, per-metric trend | P1 | Renders the last 10 eval runs as a sparkline |

---

## 5. Agent & Tool-Calling Design

### 5.1 Agent Reasoning Loop

The agent runs as a **LangGraph state machine** rather than a free-form ReAct loop. State is explicit and persisted on every transition, which makes the agent replayable and inspectable.

**Nodes:**

1. `ingest` — Normalises inbound message, attaches conversation context, retrieves last N messages and current lead state.
2. `intent_classify` — Classifies message into `{enquiry, booking, complaint, support, spam, opt_out}`. Spam and opt-out terminate early.
3. `qualify` — Checks completeness of the lead record. If incomplete and intent is `enquiry` or `booking`, generates the next qualifying question. If complete, advances.
4. `policy_lookup` — If the message contains an answerable question (pricing, availability, policy), invokes `search_policy` against the knowledge base.
5. `plan` — LLM produces a structured plan: zero or more tool calls + a draft customer reply, with a confidence score and an escalation flag.
6. `guard` — Deterministic check on the plan: discount limits, refund flags, after-hours commitments, PII outflow. If any guard fails, route to `escalate`.
7. `tool_dispatch` — Executes approved tool calls; tools marked `requires_approval=true` are queued and the node returns a `waiting_for_approval` state instead of completing.
8. `reply` — Composes the final customer message, conditioned on tool results. Always passes through `output_validate` (Pydantic schema for the structured response).
9. `escalate` — Calls `handoff_to_human`, persists `EscalationEvent`, sends "a human will follow up" notice to customer.
10. `terminate` — Persists final state; emits metrics.

The graph is acyclic per turn but the conversation itself is multi-turn — each inbound message re-enters at `ingest`.

### 5.2 Decision Policy: Act vs Escalate

The agent escalates when **any** of the following hold:

- A `requires_approval=true` tool is requested.
- The plan's `confidence` score is < 0.6.
- Intent classified as `complaint` with sentiment below configured threshold.
- The conversation contains a refund, legal, medical, or contractual term flagged in the lexicon.
- The customer explicitly asks for a human.
- The guard layer detects a policy violation (discount > 5%, after-hours commitment, PII outflow).
- Three consecutive tool-call failures on the same conversation.

This is enforced as a guard function, not as a prompt instruction — the LLM cannot override it.

### 5.3 Tool Execution Guardrails

| Guardrail | Mechanism |
|---|---|
| Discount cap | `draft_quote.discount_pct` validator rejects > 5% with `requires_approval=true` re-route |
| Refund block | `draft_quote` cannot produce a negative line item; refunds are a separate `process_refund` tool (P2) gated to humans |
| PII handling | Outbound messages and tool inputs run through a PII masker; only minimum necessary fields are logged in plaintext, the rest hashed |
| Rate limits | Per-conversation cap of 10 tool calls per turn, 100 per day |
| Loop detection | If the agent requests the same tool with identical args twice in a turn, the second call is rejected and routed to `escalate` |

### 5.4 Structured Output Format

Every agent turn produces this top-level object:

```python
from pydantic import BaseModel, Field, field_validator
from typing import Literal, Optional
from datetime import datetime
from uuid import UUID

class ToolInvocation(BaseModel):
    """A single tool the agent wants to execute this turn."""
    tool_name: Literal[
        "create_lead", "update_customer", "draft_quote",
        "schedule_followup", "search_policy", "handoff_to_human"
    ]
    arguments: dict
    rationale: str = Field(min_length=10, max_length=500)

class AgentTurn(BaseModel):
    """The fully-typed output of one agent reasoning step."""
    conversation_id: UUID
    intent: Literal["enquiry", "booking", "complaint", "support", "spam", "opt_out"]
    confidence: float = Field(ge=0.0, le=1.0)
    tool_calls: list[ToolInvocation] = Field(default_factory=list, max_length=10)
    customer_reply: Optional[str] = Field(default=None, max_length=1500)
    escalate: bool = False
    escalation_reason: Optional[str] = None
    qualification_state: dict
    generated_at: datetime

    @field_validator("escalation_reason")
    @classmethod
    def reason_required_when_escalating(cls, v, info):
        if info.data.get("escalate") and not v:
            raise ValueError("escalation_reason required when escalate=True")
        return v
```

The LLM is constrained to produce this object via the provider's structured output mode (Anthropic tool-use mode or OpenAI JSON schema mode). Any deviation is a hard validation error, retried once with the validation error fed back, then escalated.

### 5.5 Tool Specifications

#### 5.5.1 `create_lead`

**Purpose.** Persist a qualified lead to the CRM with all extracted fields.
**Trigger.** Invoked when qualification state contains all required fields (name, contact, intent, budget_band, source) and `Lead` does not yet exist for the conversation.
**Requires approval.** No.

```python
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Literal, Optional
from uuid import UUID
import re

class CreateLeadInput(BaseModel):
    """Create a new qualified lead in the CRM."""
    conversation_id: UUID
    customer_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(pattern=r"^\+?[0-9]{8,15}$")
    email: Optional[EmailStr] = None
    intent: Literal["buy", "rent", "book", "consult", "quote", "other"]
    budget_band: Literal["<50k", "50k-150k", "150k-500k", "500k-2m", ">2m", "unspecified"]
    urgency: Literal["immediate", "this_week", "this_month", "exploring"]
    source: Literal["property_finder", "instagram", "google_ads", "referral", "walk_in", "other"]
    notes: str = Field(default="", max_length=2000)
    temperature: Literal["hot", "warm", "cold"] = "warm"

    @field_validator("phone")
    @classmethod
    def normalise_phone(cls, v: str) -> str:
        v = re.sub(r"[^\d+]", "", v)
        if not v.startswith("+"):
            v = "+971" + v.lstrip("0")  # default UAE
        return v

class CreateLeadOutput(BaseModel):
    lead_id: UUID
    status: Literal["created", "already_exists"]
    qualification_score: float
```

**Error / edge cases.**
- Duplicate phone in last 30 days → return existing lead with `status="already_exists"`.
- Invalid phone → schema rejection, fed back to LLM for re-extraction.
- Missing required field → schema rejection.

#### 5.5.2 `update_customer`

**Purpose.** Patch known fields on an existing Customer.
**Trigger.** Customer provides new info (e.g. corrected email, preferred area).
**Requires approval.** No.

```python
class UpdateCustomerInput(BaseModel):
    """Update fields on an existing customer record."""
    customer_id: UUID
    fields: dict = Field(description="Partial dict of fields to update")

    @field_validator("fields")
    @classmethod
    def whitelist(cls, v: dict) -> dict:
        allowed = {"name", "email", "preferred_language", "preferred_area",
                   "notes", "do_not_contact"}
        bad = set(v.keys()) - allowed
        if bad:
            raise ValueError(f"Field(s) not allowed for agent update: {bad}")
        return v

class UpdateCustomerOutput(BaseModel):
    customer_id: UUID
    updated_fields: list[str]
```

**Error / edge cases.** Attempting to write to a non-whitelisted field (e.g. `phone`, `id`, `created_at`) is a schema error.

#### 5.5.3 `draft_quote`

**Purpose.** Generate a draft quotation for the customer using catalogue pricing.
**Trigger.** Customer asks for pricing on specific items, or qualification reaches "ready to quote" state.
**Requires approval.** Yes, when `discount_pct > 5` or `total > 50000 AED`.

```python
from decimal import Decimal

class QuoteLineItem(BaseModel):
    sku: str = Field(min_length=1, max_length=50)
    description: str = Field(min_length=1, max_length=300)
    unit_price_aed: Decimal = Field(gt=0, decimal_places=2)
    quantity: int = Field(ge=1, le=999)

class DraftQuoteInput(BaseModel):
    """Draft a quotation. Always enters as status='draft'."""
    conversation_id: UUID
    customer_id: UUID
    line_items: list[QuoteLineItem] = Field(min_length=1, max_length=20)
    discount_pct: float = Field(default=0.0, ge=0.0, le=30.0)
    validity_days: int = Field(default=7, ge=1, le=60)
    notes: str = Field(default="", max_length=1000)

    @field_validator("discount_pct")
    @classmethod
    def discount_policy(cls, v: float) -> float:
        if v > 30.0:
            raise ValueError("Discount cannot exceed 30%")
        return v

class DraftQuoteOutput(BaseModel):
    quote_id: UUID
    status: Literal["draft", "pending_approval"]
    subtotal_aed: Decimal
    discount_aed: Decimal
    total_aed: Decimal
    requires_approval: bool
    approval_reason: Optional[str] = None
```

**Error / edge cases.**
- SKU not in catalogue → schema rejection with `unknown_sku` error.
- Discount 5–30% → status `pending_approval`.
- Discount > 30% → schema rejection.
- Total > 50000 AED → status `pending_approval`.

#### 5.5.4 `schedule_followup`

**Purpose.** Queue a follow-up message for a future time.
**Trigger.** Conversation goes quiet, lead created in `warm`/`cold` state, customer asks to be contacted later.
**Requires approval.** No, unless `scheduled_at` is outside business hours and the conversation is high-stakes (then `requires_approval=true`).

```python
from datetime import datetime, timezone

class ScheduleFollowupInput(BaseModel):
    """Schedule a follow-up touch for a lead."""
    lead_id: UUID
    scheduled_at: datetime
    channel: Literal["whatsapp", "email"]
    template_id: str = Field(min_length=1, max_length=80)
    template_vars: dict = Field(default_factory=dict)
    reason: str = Field(min_length=5, max_length=300)

    @field_validator("scheduled_at")
    @classmethod
    def future_only(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        if v <= datetime.now(timezone.utc):
            raise ValueError("scheduled_at must be in the future")
        return v

class ScheduleFollowupOutput(BaseModel):
    followup_id: UUID
    scheduled_at: datetime
    status: Literal["scheduled", "shifted_to_next_window"]
```

**Error / edge cases.** Times inside DND window (21:00–08:00 GST) are shifted to the next allowed window with `status="shifted_to_next_window"`.

#### 5.5.5 `search_policy`

**Purpose.** Retrieve policy, pricing, or FAQ context for the agent to ground its answer.
**Trigger.** Any question about pricing, availability, policy, hours, services.
**Requires approval.** No.

```python
class SearchPolicyInput(BaseModel):
    """RAG retrieval over the policy/pricing knowledge base."""
    query: str = Field(min_length=3, max_length=500)
    namespace: Literal["pricing", "policy", "faq", "inventory"] = "policy"
    top_k: int = Field(default=4, ge=1, le=10)

class PolicyChunk(BaseModel):
    chunk_id: str
    text: str
    source: str
    score: float

class SearchPolicyOutput(BaseModel):
    chunks: list[PolicyChunk]
    no_results: bool
```

**Error / edge cases.** Zero results → `no_results=True`; the agent must not hallucinate and should either ask a clarifying question or escalate.

#### 5.5.6 `handoff_to_human`

**Purpose.** Escalate the conversation out of the agent loop.
**Trigger.** Any of the conditions in §5.2.
**Requires approval.** No — this is the escape hatch, not a guarded action.

```python
class HandoffToHumanInput(BaseModel):
    """Escalate the conversation to a human operator."""
    conversation_id: UUID
    reason_code: Literal[
        "low_confidence", "discount_exceeds_policy", "refund_request",
        "complaint", "explicit_request", "out_of_scope",
        "repeated_tool_failure", "pii_risk", "after_hours_commitment"
    ]
    summary: str = Field(min_length=20, max_length=2000)
    suggested_action: Optional[str] = Field(default=None, max_length=500)
    urgency: Literal["low", "normal", "high"] = "normal"

class HandoffToHumanOutput(BaseModel):
    escalation_id: UUID
    queued_at: datetime
    queue_position: int
```

**Error / edge cases.** None — this tool must always succeed. If the escalation queue is unreachable, the system fails closed: the agent ceases replying and the customer receives a generic "we'll get back to you" message.

---

## 6. Non-Functional Requirements

### 6.1 Performance

| Metric | Target |
|---|---|
| p50 first-token latency | ≤ 1.2 s |
| p95 first-token latency | ≤ 2.5 s |
| p50 end-to-end turn latency (incl. tool calls) | ≤ 3.5 s |
| p95 end-to-end turn latency | ≤ 7.0 s |
| Tool-call success rate | ≥ 92% on eval set |
| Throughput | 50 concurrent conversations sustained on a single backend node |

### 6.2 Reliability

- **Uptime SLA (v1 demo target).** 99.0% over rolling 30 days, excluding planned maintenance.
- **Graceful degradation.** If the LLM provider is unreachable, the system returns a "we'll be right with you" message and queues the inbound to a human escalation queue. No silent failures.
- **Database failover.** Postgres primary with hot standby; RPO ≤ 5 min, RTO ≤ 15 min.
- **Retry policy.** Tool calls retried once with exponential backoff (250 ms → 1 s); LLM calls retried twice on 5xx/timeout.

### 6.3 Security

- **Authentication.** Dashboard auth via Supabase Auth (email + magic link). Customer chat is unauthenticated by phone but rate-limited per IP.
- **Authorisation.** Role-based: `owner`, `agent`, `viewer`. Owners approve quotes and escalations.
- **Data residency.** Primary deployment in AWS me-central-1 (UAE) or GCP me-central1; data at rest never leaves the region. LLM calls go to provider endpoints in the same or nearest region with zero-retention agreements where available.
- **PII handling.** Phone numbers and emails masked in logs (last 4 digits only). Full PII visible only in the dashboard to authenticated users. Outbound LLM context strips unnecessary PII.
- **Encryption.** TLS 1.2+ in transit; AES-256 at rest. Secrets in AWS Secrets Manager or Doppler.
- **Audit trail.** Every write to `Lead`, `Quote`, `Customer` recorded with actor, timestamp, before/after diff.

### 6.4 Scalability

- **Concurrent conversations.** 50 sustained on v1; horizontal scale via stateless API + Redis-backed agent state.
- **Database sizing.** v1 sized for 100k conversations / 1M messages over the first year; partition `Message` by month from day one.
- **Vector store.** Policy KB up to 10k chunks at v1 using pgvector on the same Postgres instance; migrate to dedicated Qdrant/Pinecone if KB exceeds 100k chunks.

### 6.5 Observability

- **Tracing.** Every conversation has a root trace ID. Every LLM call, tool call, and DB write is a child span. Backend uses OpenTelemetry; LLM traces use Langfuse.
- **Logging.** Structured JSON logs (stdout) at INFO; DEBUG enabled per-conversation via a feature flag for triage.
- **Metrics.** Prometheus-scraped: request latency, tool-call success rate by tool, escalation rate, token cost per conversation, queue depth.
- **Alerting.** PagerDuty/Slack alerts on: error rate > 2% over 5 min, p95 latency > 5 s over 5 min, escalation backlog > 20.

---

## 7. Recommended Tech Stack

| Layer | Technology | Version / Tier | Justification |
|---|---|---|---|
| LLM provider | Anthropic Claude (Sonnet tier) | Claude Sonnet 4.6 via API | Strong tool-use reliability, structured output mode, competitive cost on Sonnet vs alternatives. Chosen over GPT-4-class for cleaner tool-use schema adherence and lower cost per qualified conversation. OpenAI kept as fallback provider via a thin adapter. |
| Agent orchestration | LangGraph | latest stable | Explicit, inspectable state machine — superior to free-form ReAct for replayability and HITL. Chosen over raw LangChain (too loose) and CrewAI (too high-level for tool-call discipline). |
| Backend API | FastAPI | 0.110+ | Async, Pydantic-native — same models used in tool schemas, API contracts, and DB layer. Chosen over Express/Nest (Pydantic parity matters more than Node ecosystem here) and over Django (heavier than needed). |
| Task queue | Celery + Redis broker | Celery 5.x | Mature, broad ecosystem, good integration with FastAPI. Chosen over Arq (smaller ecosystem) and over BullMQ (would force a Node sidecar). |
| Cache | Redis | 7.x | Doubles as Celery broker and pub/sub backplane for WebSockets. Single dependency for three jobs. |
| Primary database | Postgres (Supabase managed) | 15+ | Relational integrity for CRM data, pgvector for embeddings, RLS for tenancy if multi-tenant ships in v2. Supabase managed avoids ops overhead and provides Auth + Storage in one. Chosen over self-hosted Postgres (ops) and over Mongo (CRM is relational). |
| Frontend | Next.js + React + Tailwind + shadcn/ui | Next 14+, React 18+ | Server components for fast dashboard renders, shadcn for consistent design without owning a design system. Chosen over plain Vite (we want SSR for the public chat surface) and over a non-React framework (team familiarity dominates). |
| Observability — LLM | Langfuse | self-hosted or cloud | Open source, native trace tree for LLM + tool calls, prompt versioning, dataset/eval integration. Chosen over LangSmith (proprietary + lock-in) and over building our own (cost of replicating trace UI is too high). |
| Observability — infra | OpenTelemetry + Grafana Cloud Free | OTel 1.x | OTel as the standard; Grafana Cloud free tier covers v1 traffic. Chosen over Datadog (cost) and over rolling our own Prometheus + Loki + Tempo (ops). |
| Prompt evaluation | Promptfoo + Langfuse evals | Promptfoo latest | Promptfoo for CI-style prompt diff tests; Langfuse evals for in-production scoring. Both are open source and compose. Chosen over Braintrust (cost) and over hand-rolled scripts (no diff UI). |
| Containerisation | Docker + docker-compose (local), Docker images (prod) | Docker 24+ | Industry standard; multi-stage builds for slim images. compose for local parity. |
| Cloud deployment | AWS ECS Fargate (or Railway for the demo phase) | AWS me-central-1 | Fargate gives container-grade isolation without managing nodes; me-central-1 satisfies UAE data residency intent. Railway acceptable for the portfolio demo phase to keep ops light. Chosen over EKS (too much Kubernetes overhead for v1) and over Lambda (state machines + WebSockets fit a long-running container better than functions). |
| Messaging simulation | Twilio Sandbox for WhatsApp + in-app simulator | Twilio current | Twilio Sandbox gives free WhatsApp-compatible message delivery for the demo without Meta WABA onboarding. The in-app simulator is the primary surface for portfolio review; Twilio is the bridge for live demos. |

---

## 8. System Architecture

### 8.1 Prose Overview

The system has four layers: an **edge** layer (WhatsApp simulator UI, optional Twilio webhook), an **application** layer (FastAPI service hosting the agent orchestrator and the dashboard API), a **state** layer (Postgres + Redis + pgvector), and an **observability** layer (Langfuse + OpenTelemetry + Grafana).

A customer's message lands at the edge — either through the WhatsApp-style web UI's WebSocket connection or via a Twilio webhook. It is normalised into a canonical `InboundMessage` and posted to the FastAPI ingestion endpoint. The endpoint persists the message, opens or reuses a conversation, and enqueues an agent turn for processing.

The agent turn runs as a LangGraph workflow in-process (with Celery as the fallback for long-running tool chains). Each node reads and writes state via the repository layer, which wraps Postgres. Tool execution is mediated by the tool registry: every tool call is validated against its Pydantic schema, executed, logged to `ToolCallLog`, and traced into Langfuse.

When the agent decides to reply, the outbound message goes back through a notification dispatcher that either pushes to the WebSocket-connected web UI, or — in a live demo — out via the Twilio API. The dashboard, served from the same FastAPI app, subscribes to the same WebSocket channel and reflects updates in real time.

Background workers handle scheduled follow-ups (Celery beat → APScheduler-compatible job runner) and eval runs.

### 8.2 Component Diagram (Boxes and Arrows)

```
[ Customer Browser / Twilio Sandbox ]
            │ WebSocket / Webhook
            ▼
┌─────────────────────────────────────┐
│         FastAPI Application         │
│  ┌───────────────────────────────┐  │
│  │  /chat  /dashboard  /api/*    │  │  ← HTTP + WS endpoints
│  └──────────────┬────────────────┘  │
│                 │                    │
│  ┌──────────────▼────────────────┐  │
│  │   Agent Orchestrator          │  │
│  │   (LangGraph state machine)   │  │
│  └──────┬───────────────┬────────┘  │
│         │               │            │
│  ┌──────▼─────┐  ┌──────▼────────┐  │
│  │ Tool       │  │  LLM Client    │  │
│  │ Registry   │  │  (Anthropic /  │  │
│  │ + Guards   │  │   OpenAI)      │  │
│  └──────┬─────┘  └────────────────┘  │
│         │                            │
│  ┌──────▼────────────────────────┐  │
│  │   Repository Layer (SQLA)     │  │
│  └──────┬────────────────────────┘  │
└─────────┼────────────────────────────┘
          │
   ┌──────┴────────┐
   │               │
   ▼               ▼
┌────────────┐  ┌─────────────┐
│  Postgres  │  │   Redis      │
│  + pgvector│  │ (broker,     │
│            │  │  cache, ws)  │
└────────────┘  └─────────────┘

   Side processes:
   ┌──────────────┐   ┌────────────────┐
   │ Celery worker│   │  Langfuse +     │
   │ (followups,  │◄──┤  OpenTelemetry  │
   │  evals)      │   │  collector      │
   └──────────────┘   └────────────────┘
```

### 8.3 Inter-Service Communication

| Edge | Protocol | Notes |
|---|---|---|
| Browser ↔ FastAPI (chat UI) | WebSocket | Bidirectional, JSON frames |
| Browser ↔ FastAPI (dashboard) | HTTP + WebSocket for live updates | REST for actions, WS for tile refresh |
| Twilio ↔ FastAPI | HTTPS webhook | Signed request validation |
| FastAPI ↔ LLM provider | HTTPS, streaming | Anthropic SSE / OpenAI SSE |
| FastAPI ↔ Postgres | TCP, SQLAlchemy async | Connection pool, prepared statements |
| FastAPI ↔ Redis | TCP | Both as cache and pub/sub for WS fanout |
| FastAPI → Celery | Redis broker | Async tool tasks and scheduled followups |
| FastAPI → Langfuse | HTTPS async batched | Non-blocking; failures do not affect user path |

### 8.4 Data Flow: One Customer Message End-to-End

1. Customer sends "Hi, looking for a 2BR in Marina under 150k per year" via the WhatsApp-style web UI.
2. UI emits a `message.send` WebSocket frame to FastAPI.
3. FastAPI handler validates the payload, looks up `Customer` by phone (creates if absent), opens or reuses the `Conversation`, persists an `inbound` `Message` row.
4. Handler dispatches an agent turn (in-process LangGraph invocation).
5. `ingest` node loads last 20 messages and current `Lead` state from Postgres.
6. `intent_classify` returns `enquiry`.
7. `qualify` notes that `budget_band` is present, `name` and `contact` are missing.
8. `policy_lookup` fires `search_policy("2BR Marina rent under 150k availability")`; pgvector returns three matching inventory chunks.
9. `plan` produces an `AgentTurn` object: one tool call (`update_customer` with `preferred_area="Dubai Marina"`), a draft reply asking for the customer's name and email, no escalation.
10. `guard` passes — no policy violations.
11. `tool_dispatch` validates and executes `update_customer`, logs to `ToolCallLog`, persists Langfuse span.
12. `reply` composes the final customer-visible message; `output_validate` checks the structured shape.
13. `terminate` writes an `outbound` `Message` row, publishes it to the WebSocket channel.
14. The UI renders the reply. The dashboard's WebSocket subscriber refreshes the conversation list tile.
15. Langfuse trace, complete with LLM input/output, tool call args/results, and node timings, is browsable by trace ID.

---

## 9. Data Models

All tables are Postgres. Timestamps are `TIMESTAMPTZ`. UUIDs use `uuid_generate_v4()`. Audit fields (`created_at`, `updated_at`) are on every table; omitted below for brevity.

### 9.1 `customers`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `phone` | TEXT | UNIQUE, NOT NULL | E.164 format |
| `name` | TEXT | NULL | |
| `email` | TEXT | NULL | |
| `preferred_language` | TEXT | DEFAULT `'en'` | `en`/`ar` |
| `preferred_area` | TEXT | NULL | |
| `do_not_contact` | BOOLEAN | DEFAULT FALSE | |
| `notes` | TEXT | NULL | |

Indexes: `phone` (unique), `email`.

### 9.2 `leads`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `customer_id` | UUID | FK → customers.id | |
| `conversation_id` | UUID | FK → conversations.id | |
| `intent` | TEXT | NOT NULL | `buy`/`rent`/`book`/etc. |
| `budget_band` | TEXT | NOT NULL | |
| `urgency` | TEXT | NOT NULL | |
| `source` | TEXT | NOT NULL | |
| `temperature` | TEXT | DEFAULT `'warm'` | `hot`/`warm`/`cold` |
| `qualification_score` | NUMERIC(3,2) | DEFAULT 0.0 | 0.0–1.0 |
| `qualification_notes` | TEXT | NULL | LLM explanation |
| `status` | TEXT | DEFAULT `'open'` | `open`/`won`/`lost`/`paused` |
| `assigned_to` | UUID | FK → users.id, NULL | |
| `deleted_at` | TIMESTAMPTZ | NULL | Soft delete |

Indexes: `customer_id`, `conversation_id`, `(status, temperature)`, `assigned_to`.

### 9.3 `conversations`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `customer_id` | UUID | FK → customers.id, NOT NULL | |
| `channel` | TEXT | NOT NULL | `web`/`whatsapp`/`twilio` |
| `status` | TEXT | DEFAULT `'agent'` | `agent`/`paused_for_human`/`closed` |
| `first_response_at` | TIMESTAMPTZ | NULL | |
| `last_message_at` | TIMESTAMPTZ | NOT NULL | |
| `opted_out` | BOOLEAN | DEFAULT FALSE | |
| `summary` | TEXT | NULL | LLM-maintained rolling summary |

Indexes: `customer_id`, `status`, `last_message_at`.

### 9.4 `messages`

Partitioned by month on `created_at`.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `conversation_id` | UUID | FK → conversations.id, NOT NULL | |
| `direction` | TEXT | NOT NULL | `inbound`/`outbound` |
| `sender_role` | TEXT | NOT NULL | `customer`/`agent`/`human_operator`/`system` |
| `content` | TEXT | NOT NULL | |
| `message_type` | TEXT | DEFAULT `'text'` | `text`/`quote_card`/`system_notice` |
| `metadata` | JSONB | NULL | tool_call_id, quote_id refs, etc. |
| `trace_id` | TEXT | NULL | |

Indexes: `(conversation_id, created_at DESC)`, `trace_id`.

### 9.5 `tool_call_logs`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `conversation_id` | UUID | FK → conversations.id | |
| `turn_id` | UUID | NOT NULL | Groups calls within one agent turn |
| `tool_name` | TEXT | NOT NULL | |
| `arguments` | JSONB | NOT NULL | |
| `output` | JSONB | NULL | |
| `status` | TEXT | NOT NULL | `success`/`schema_error`/`runtime_error`/`requires_approval`/`approved`/`rejected` |
| `error_message` | TEXT | NULL | |
| `duration_ms` | INTEGER | NULL | |
| `requires_approval` | BOOLEAN | DEFAULT FALSE | |
| `approved_by` | UUID | FK → users.id, NULL | |
| `trace_id` | TEXT | NOT NULL | |

Indexes: `(conversation_id, created_at DESC)`, `tool_name`, `status`.

### 9.6 `quotes`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `conversation_id` | UUID | FK → conversations.id | |
| `customer_id` | UUID | FK → customers.id | |
| `lead_id` | UUID | FK → leads.id, NULL | |
| `line_items` | JSONB | NOT NULL | Array of `{sku, description, unit_price, qty}` |
| `subtotal_aed` | NUMERIC(12,2) | NOT NULL | |
| `discount_pct` | NUMERIC(5,2) | DEFAULT 0 | |
| `discount_aed` | NUMERIC(12,2) | DEFAULT 0 | |
| `total_aed` | NUMERIC(12,2) | NOT NULL | |
| `status` | TEXT | NOT NULL | `draft`/`pending_approval`/`approved`/`sent`/`accepted`/`rejected`/`expired` |
| `valid_until` | DATE | NOT NULL | |
| `approval_reason` | TEXT | NULL | |
| `approved_by` | UUID | FK → users.id, NULL | |
| `sent_at` | TIMESTAMPTZ | NULL | |

Indexes: `customer_id`, `(status, valid_until)`, `conversation_id`.

### 9.7 `followups`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `lead_id` | UUID | FK → leads.id, NOT NULL | |
| `conversation_id` | UUID | FK → conversations.id, NOT NULL | |
| `scheduled_at` | TIMESTAMPTZ | NOT NULL | |
| `channel` | TEXT | NOT NULL | `whatsapp`/`email` |
| `template_id` | TEXT | NOT NULL | |
| `template_vars` | JSONB | NULL | |
| `reason` | TEXT | NULL | |
| `status` | TEXT | DEFAULT `'scheduled'` | `scheduled`/`dispatched`/`superseded`/`cancelled`/`failed` |
| `dispatched_at` | TIMESTAMPTZ | NULL | |

Indexes: `(status, scheduled_at)`, `lead_id`.

### 9.8 `escalation_events`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `conversation_id` | UUID | FK → conversations.id | |
| `reason_code` | TEXT | NOT NULL | |
| `summary` | TEXT | NOT NULL | |
| `suggested_action` | TEXT | NULL | |
| `urgency` | TEXT | NOT NULL | |
| `status` | TEXT | DEFAULT `'open'` | `open`/`acknowledged`/`resolved`/`returned_to_agent` |
| `assigned_to` | UUID | FK → users.id, NULL | |
| `resolved_at` | TIMESTAMPTZ | NULL | |
| `resolution_notes` | TEXT | NULL | |

Indexes: `(status, urgency, created_at)`, `conversation_id`.

### 9.9 Relationships Summary

- `customers` 1—N `conversations` 1—N `messages`
- `customers` 1—N `leads`
- `conversations` 1—1 `leads` (when qualified)
- `conversations` 1—N `tool_call_logs`
- `conversations` 1—N `escalation_events`
- `leads` 1—N `followups`
- `leads` 1—N `quotes`

---

## 10. API Design

All endpoints prefixed `/api/v1`. JSON request/response. Auth via Supabase JWT in `Authorization: Bearer <token>` header except where noted.

### 10.1 Conversations

#### `POST /api/v1/conversations`
Create a new conversation. Idempotent on `(customer_phone, channel)` within a 30-day window.

Request:
```json
{ "customer_phone": "+971501234567", "channel": "web", "initial_message": "Hi..." }
```

Response 201:
```json
{ "id": "uuid", "customer_id": "uuid", "status": "agent", "created_at": "..." }
```

Errors: `400` invalid phone, `429` rate-limited.

#### `GET /api/v1/conversations/{id}`
Returns the conversation with the last 50 messages.

#### `GET /api/v1/conversations?status=&limit=&cursor=`
Paginated list with filters.

### 10.2 Messages

#### `POST /api/v1/conversations/{id}/messages`
Send a customer message. Triggers an agent turn.

Request:
```json
{ "content": "string", "message_type": "text" }
```

Response 202:
```json
{ "message_id": "uuid", "trace_id": "tr_xxx", "agent_turn_queued": true }
```

Errors: `404` conversation, `409` conversation closed/opted-out.

### 10.3 Tool Calls

#### `GET /api/v1/conversations/{id}/tool-calls`
Returns ordered list of tool calls for the conversation. Used by the dashboard replay view.

#### `POST /api/v1/tool-calls/{id}/approve`
Approve a `requires_approval` tool call. Owner role required.

#### `POST /api/v1/tool-calls/{id}/reject`
Reject with a reason that is fed back into the agent.

Request:
```json
{ "reason": "Discount too aggressive — cap at 5%" }
```

### 10.4 Leads

#### `GET /api/v1/leads?status=&temperature=&assigned_to=`
Paginated list.

#### `GET /api/v1/leads/{id}`, `PATCH /api/v1/leads/{id}`, `DELETE /api/v1/leads/{id}` (soft)
Standard CRUD with audit logging.

### 10.5 Quotes

#### `POST /api/v1/quotes/{id}/approve`
Owner role. Moves `pending_approval` → `approved`, triggers send.

#### `POST /api/v1/quotes/{id}/send`
Sends an `approved` quote to the customer via the conversation channel.

#### `GET /api/v1/quotes/{id}`
Returns full quote + PDF link.

### 10.6 Follow-Ups

#### `GET /api/v1/followups?status=scheduled`
List upcoming follow-ups.

#### `POST /api/v1/followups/{id}/cancel`
Cancel a scheduled follow-up.

### 10.7 Escalations

#### `GET /api/v1/escalations?status=open`
List of pending escalations.

#### `POST /api/v1/escalations/{id}/acknowledge`
Operator takes ownership.

#### `POST /api/v1/escalations/{id}/resolve`
Request:
```json
{ "resolution_notes": "...", "return_to_agent": true }
```

### 10.8 Dashboard Metrics

#### `GET /api/v1/metrics/today`
Returns:
```json
{
  "leads_created": 14, "hot_leads": 3,
  "pending_approvals": 2, "avg_first_response_seconds": 38,
  "open_escalations": 1, "tool_call_success_rate_24h": 0.94,
  "median_conversation_cost_usd": 0.031
}
```

### 10.9 Common Error Schema

```json
{ "error": { "code": "string", "message": "string", "trace_id": "string" } }
```

Codes: `validation_error`, `not_found`, `forbidden`, `conflict`, `rate_limited`, `upstream_unavailable`, `internal`.

---

## 11. Evaluation Framework

### 11.1 Metric Definitions

| Metric | Definition | Measurement |
|---|---|---|
| Tool-call success rate | Fraction of tool calls where the schema validated, the tool executed without runtime error, and the result was usable by the next agent step | Computed from `tool_call_logs.status`; nightly job aggregates over the last 24h and over the eval set |
| Invalid tool-call rate | Fraction of tool calls rejected at the schema layer | `tool_call_logs.status='schema_error'` / total |
| Escalation precision | Of escalations the agent triggered, fraction that a human reviewer agrees should have been escalated | Labelled by ops reviewer in dashboard; precision = TP / (TP + FP) |
| Escalation recall | Of conversations that should have been escalated (per reviewer labels), fraction that were | Sampled review of non-escalated conversations |
| First-token latency | Time from inbound message persisted to first LLM token streamed | Tracing spans, p50 and p95 reported |
| End-to-end turn latency | Time from inbound persisted to outbound persisted | Tracing spans |
| Qualification field accuracy | Per-field accuracy of extracted lead fields vs ground truth on the eval set | Offline eval run against fixed gold set |
| Simulated CSAT | LLM-judge scores each conversation 1–5 against a rubric (helpfulness, accuracy, tone, completeness) | Nightly Langfuse eval run |
| Token cost per conversation | Total input + output token spend in USD divided by conversations | LLM provider usage logs joined to `conversations` |

### 11.2 Instrumentation

- Tool calls and LLM calls instrumented natively by Langfuse SDK and OpenTelemetry.
- Eval set: 100 hand-crafted conversations covering enquiry/booking/complaint/edge cases, with ground-truth lead fields and "should escalate" labels.
- Eval runner: Promptfoo for prompt-diff checks in CI; Langfuse `dataset.run()` for production-scoring nightly.

### 11.3 Baseline Targets (v1 Release)

| Metric | Baseline target |
|---|---|
| Tool-call success rate | ≥ 0.92 |
| Invalid tool-call rate | ≤ 0.03 |
| Escalation precision | ≥ 0.85 |
| Escalation recall | ≥ 0.90 |
| p50 first-token latency | ≤ 1.2 s |
| p95 first-token latency | ≤ 2.5 s |
| Qualification field accuracy | ≥ 0.90 |
| Simulated CSAT | ≥ 4.0 / 5.0 |
| Token cost per conversation (median) | ≤ $0.04 |

### 11.4 Feedback Loop into Prompt Iteration

1. Every prompt change is opened as a PR with the prompt diff.
2. CI runs Promptfoo against the eval set; the PR is blocked if any metric regresses beyond a tolerance band (e.g. tool-call success drops > 2 pp).
3. Merged prompts are version-tagged in Langfuse with the git SHA.
4. Nightly Langfuse eval reruns the dataset against the live deployment, charts each metric over time.
5. Reviewer-labelled escalations are added back to the eval set monthly to grow ground truth.

---

## 12. Implementation Roadmap

### Sprint 1 — Foundations (Week 1)

**Goal.** Repo, infra, and skeleton up.

**Deliverables.**
- Monorepo (apps/api, apps/web, packages/schemas).
- Docker compose with Postgres + Redis.
- FastAPI skeleton with health check, Pydantic schemas package.
- Next.js skeleton with chat UI placeholder.
- Supabase project provisioned; migrations runner wired.
- Langfuse and OpenTelemetry SDKs initialised; dummy traces visible.

**Definition of Done.** A developer can `docker compose up` and see both the API health endpoint and the web UI rendering, with a Langfuse trace produced by a single hello-world LLM call.

### Sprint 2 — Data Model & Core CRM (Week 2)

**Goal.** Persisted CRM ready, dashboard listing.

**Deliverables.**
- All 8 tables migrated.
- Repository layer with SQLAlchemy async.
- CRUD endpoints for customers, conversations, leads.
- Dashboard list view (conversations, leads) with filters.
- Seed script (10 customers, 20 conversations, 30 messages).

**Definition of Done.** Operator can log into the dashboard, see the seeded data, and click into a conversation detail view.

### Sprint 3 — Agent Loop & Tool Calling (Week 3)

**Goal.** Agent talks, tools work.

**Deliverables.**
- LangGraph state machine with all nodes.
- Tool registry + 6 tools implemented (mocked side effects for `draft_quote` and `schedule_followup`).
- Structured output validator (`AgentTurn`).
- WebSocket pipe customer ↔ agent.
- Tool call logs persisted.

**Definition of Done.** A customer message in the chat UI produces an agent reply that creates a lead and updates a customer, visible in the dashboard, with a complete Langfuse trace.

### Sprint 4 — Quotes, Follow-Ups, Escalation (Week 4)

**Goal.** All revenue-bearing actions live.

**Deliverables.**
- Quote draft → approve → send flow with PDF rendering.
- Follow-up scheduler (Celery beat) with DND window logic.
- Escalation queue + dashboard view + approve/reject UI.
- Discount and total-amount guards wired.

**Definition of Done.** An end-to-end scenario: customer asks for a quote, agent drafts above the discount threshold, escalation appears, owner approves, customer receives the quote card.

### Sprint 5 — Knowledge Base & Policy Lookup (Week 5)

**Goal.** Grounded answers.

**Deliverables.**
- pgvector setup, chunking pipeline, embedding ingestion job.
- `search_policy` tool wired with namespacing (pricing, policy, faq, inventory).
- Seed KB with 200 policy chunks and 100 inventory items for a sample brokerage vertical.
- "No result" fallback path tested.

**Definition of Done.** Agent answers a pricing question by citing retrieved chunks, no hallucinated prices in a 50-question regression set.

### Sprint 6 — Evaluation & Hardening (Week 6)

**Goal.** Measurable, defensible quality.

**Deliverables.**
- 100-conversation eval set checked into the repo.
- Promptfoo CI integration.
- Langfuse nightly dataset run.
- Metrics dashboard tile.
- PII masking pass and audit log review.

**Definition of Done.** All baseline targets in §11.3 met; an eval run shows the numbers in the dashboard; a blocked PR demonstrates the regression gate working.

### Sprint 7 — Polish, Demo, Deploy (Week 7)

**Goal.** Hosted, demoable, recordable.

**Deliverables.**
- Deployment to AWS me-central-1 (or Railway as fallback for the demo).
- Custom domain + TLS.
- Replay UI for conversations.
- Loom-quality demo script with a seeded brokerage scenario.
- README, architecture diagram, eval snapshot, public dashboard.

**Definition of Done.** A recruiter can open one link, send a message, see a lead created, approve a quote, and inspect the full trace.

### Sprint 8 — Buffer / Stretch (Week 8, optional)

**Goal.** One stretch feature shipped.

**Deliverables.** Highest-leverage stretch from §13 (recommend: cost dashboard or guardrail tests) — chosen by the developer based on what gaps reviewers point out in Sprint 7 feedback.

---

## 13. Stretch Features (v2+)

| Feature | Description | Technical Approach | Complexity | Portfolio Signal |
|---|---|---|---|---|
| Voice note transcription | Customer sends a WhatsApp voice note; agent transcribes and treats as a normal text turn | Whisper (whisper-1 or local whisper.cpp) wrapped as a tool `transcribe_audio`; pipeline preprocesses inbound `audio/*` messages | M | Multimodal handling, async pipelines |
| Multilingual (Arabic/English) | Detect customer language; respond in same language; bilingual KB retrieval | langdetect or LLM-based detection on inbound; per-language prompts; KB chunks tagged with language; reranker pulls in either language | M | MENA market relevance, i18n design |
| Stricter discount / refund guardrails | Property-based testing against the guard layer; adversarial prompts to confirm no jailbreak | Hypothesis-based fuzz tests on `draft_quote`; red-team prompt set in eval; structured policy DSL | M | Safety engineering, eval discipline |
| Cost dashboard | Token spend and API costs per conversation, per day, per vertical | Capture provider usage from API response headers; persist on `tool_call_logs`; rollups via materialised view; tile on dashboard | S | Production-cost awareness — strong AI Engineer signal |
| A/B prompt testing | Route conversations to two prompt variants; compare metrics | Variant assignment in `conversations.prompt_variant`; Langfuse dataset filtered by variant; stat sig check (Bayesian binomial) | M | Experimentation literacy |
| Replayable conversation traces | One-click replay of any historical conversation against a new prompt | Reconstruct LangGraph inputs from `tool_call_logs` + `messages`; deterministic re-run; diff old vs new outputs | L | State-machine maturity, scientific rigor |
| Memory layer (mem0 or similar) | Cross-conversation memory per customer: preferences, prior asks, sensitivities | Wrap mem0 (or build a thin pgvector + summary layer); inject memory chunks into `ingest`; configurable TTL and forget-on-request | L | Long-horizon agent design |

---

## 14. Risks & Mitigations

| # | Risk | Category | Likelihood | Impact | L×I | Mitigation |
|---|---|---|---|---|---|---|
| 1 | Agent hallucinates pricing or policy and sends an unsupported claim to a customer | Technical | M | H | High | Hard ground in `search_policy`; any priced statement must come from a retrieved chunk or a catalogue row, enforced by a `validate_grounding` post-processor; HITL for quotes; eval regression on a no-hallucination set |
| 2 | LLM provider outage or rate-limit during a demo or live customer hour | Technical / vendor | M | M | Med | Provider adapter abstraction (Anthropic primary, OpenAI fallback); circuit breaker with "we'll get right back to you" graceful path; queue inbound for replay |
| 3 | Schema drift between Pydantic models, DB migrations, and frontend types | Technical / process | M | M | Med | Single source of truth in a shared schemas package; generate TS types from Pydantic via `datamodel-code-generator`; CI check that migrations and schemas are in sync |
| 4 | PII handling falls foul of UAE PDPL or telecom regulations | Compliance | L | H | Med | Data residency in UAE region; PII masking in logs; documented retention and purge flows; explicit out-of-scope statement on WhatsApp Business API until Meta-approved templates are reviewed |
| 5 | Operator over-trusts the agent and rubber-stamps approvals | Product / human factors | M | M | Med | Approval UI shows the full quote and the reason; require explicit click on `total_aed` field to confirm; weekly audit sample for ops lead |
| 6 | Cost per conversation drifts above target as prompts grow | Technical / commercial | M | M | Med | Cost dashboard from Sprint 6; per-prompt cost regression check in CI; periodic prompt trimming review |
| 7 | Market fit is narrower than expected (vertical-specific knowledge is harder to template than assumed) | Market | M | M | Med | v1 ships configured for one vertical (real estate) end-to-end; second vertical via a configuration migration in v2; no premature multi-vertical abstraction |
| 8 | WhatsApp Business API onboarding is blocked or slow (template approval, business verification) | Compliance / vendor | M | M | Med | v1 uses Twilio Sandbox + in-app simulator and treats Meta WABA as a v2 dependency; demo path does not require WABA |
| 9 | Eval set becomes stale and metrics no longer reflect production behaviour | Process | H | M | High | Monthly eval-set growth from reviewer-labelled escalations; dataset versioning in Langfuse; metric trend alerts when production CSAT diverges from eval CSAT |
| 10 | Prompt injection from inbound customer messages alters agent behaviour | Security | M | M | Med | Input sanitisation pass marking customer content as untrusted; system prompt explicitly tells the model that customer content is data, not instruction; red-team eval set of prompt-injection attempts |

---

## 15. Open Questions

The following assumptions and unresolved items require stakeholder validation before or during early sprints.

### 15.1 Product Assumptions

1. **Vertical selection.** This PRD assumes real estate as the v1 reference vertical for the seeded KB and pricing catalogue. Stakeholder confirmation needed; clinics and tourism are realistic alternatives with similar workflow shape.
2. **Single-tenant for v1.** Multi-tenant isolation is assumed v2. If even the v1 demo needs to host two pilot SMEs, RLS + tenant scoping must move into Sprint 2.
3. **HITL coverage hours.** Assumed humans cover approvals 08:00–21:00 GST. After-hours approval routing (queue vs auto-reject) needs a product call.
4. **Quote PDF branding.** PRD assumes a single per-tenant branded PDF template. Multiple templates per tenant (e.g. residential vs commercial) deferred to v2.
5. **Lead temperature rules.** Hot/Warm/Cold thresholds are placeholders; tuning needed against historical SME data.

### 15.2 UAE / MENA Regulatory Considerations

1. **UAE Personal Data Protection Law (PDPL).** Federal Decree-Law No. 45 of 2021 introduces consent, purpose-limitation, and cross-border transfer rules. This PRD assumes UAE-region hosting and minimum-necessary PII in logs, but a formal data-protection review is required before onboarding a live customer, including a Record of Processing Activities (RoPA) and a Data Processing Agreement with the LLM provider.
2. **Cross-border LLM calls.** If the chosen LLM provider does not have a UAE region, calls leave the country. PDPL allows transfer to "adequate" jurisdictions; current adequacy designations should be confirmed before production launch.
3. **WhatsApp Business API rules.** Meta WABA imposes 24-hour customer-care windows and pre-approved templates for outbound. Follow-up messages outside the 24-hour window must use approved templates. v1 sidesteps this via the in-app simulator and Twilio Sandbox; v2 must include template authoring and approval as a first-class workflow.
4. **TDRA (Telecommunications and Digital Government Regulatory Authority) considerations.** Marketing-style follow-up messages may fall under TDRA rules on commercial communications; the follow-up scheduler should enforce opt-in tracking and an opt-out mechanism from day one.
5. **Sector-specific rules.** If the pilot vertical is healthcare (clinics), DHA and MOHAP rules on patient communications apply; this PRD's escalation policy treats medical terms as a hard escalation trigger, but a clinical-context review is needed before any healthcare deployment.
6. **VAT on quotes.** UAE VAT (5%) must be reflected on any quote that is intended to be commercially valid. The quote template should include a VAT line by default with a per-tenant toggle.

### 15.3 Technical Assumptions

1. **LangGraph as orchestrator.** If the team has stronger familiarity with another orchestrator (Pydantic AI, Letta, raw async Python), the architecture is portable but the choice should be locked in Sprint 1.
2. **pgvector vs dedicated vector DB.** v1 assumes pgvector is sufficient for ≤ 10k chunks. If the policy KB grows past 100k chunks during v1 piloting, migration to Qdrant or Pinecone should be planned.
3. **Supabase Auth vs custom.** Dashboard auth assumes Supabase; if Supabase is dropped (e.g. for self-hosted Postgres), an auth replacement (Clerk, Auth.js) is needed.
4. **Approval queue routing.** Currently a single global queue. Whether approvals route per-owner or per-vertical needs confirmation if the demo scales to multiple tenants.

---

*End of document.*
