"""The six agent tools (PRD §5.5), each wired to the repository layer.

Handlers receive a *validated* input model and a ToolContext. They are pure side
effects against the DB — all reasoning lives in the agent, all validation in the
schemas, all persistence here.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sme_schemas import (
    CreateLeadInput,
    CreateLeadOutput,
    DraftQuoteInput,
    DraftQuoteOutput,
    HandoffToHumanInput,
    HandoffToHumanOutput,
    ScheduleFollowupInput,
    ScheduleFollowupOutput,
    SearchPolicyInput,
    SearchPolicyOutput,
    UpdateCustomerInput,
    UpdateCustomerOutput,
)

from ..repositories import customers as cust_repo
from ..repositories import escalations as esc_repo
from ..repositories import followups as fu_repo
from ..repositories import leads as lead_repo
from ..repositories import quotes as quote_repo
from .registry import ToolContext, registry


def _qualification_score(inp: CreateLeadInput) -> float:
    score = 0.5
    if inp.urgency in ("immediate", "this_week"):
        score += 0.2
    if inp.budget_band != "unspecified":
        score += 0.2
    if inp.email:
        score += 0.1
    return round(min(score, 1.0), 2)


@registry.register("create_lead", input_model=CreateLeadInput, output_model=CreateLeadOutput)
async def create_lead(inp: CreateLeadInput, ctx: ToolContext) -> CreateLeadOutput:
    """Persist a qualified lead to the CRM."""
    assert ctx.customer_id is not None
    existing = await lead_repo.find_recent_for_customer(ctx.session, ctx.customer_id)
    if existing is not None:
        return CreateLeadOutput(
            lead_id=existing.id,
            status="already_exists",
            qualification_score=float(existing.qualification_score),
        )

    # Backfill the customer's name from the lead if we didn't have it.
    customer = await cust_repo.get(ctx.session, ctx.customer_id)
    if customer is not None and not customer.name and inp.customer_name:
        await cust_repo.update_fields(ctx.session, customer, {"name": inp.customer_name})

    score = _qualification_score(inp)
    lead = await lead_repo.create(
        ctx.session,
        customer_id=ctx.customer_id,
        conversation_id=inp.conversation_id,
        intent=inp.intent,
        budget_band=inp.budget_band,
        urgency=inp.urgency,
        source=inp.source,
        temperature=inp.temperature,
        qualification_score=score,
        qualification_notes=inp.notes or None,
    )
    return CreateLeadOutput(lead_id=lead.id, status="created", qualification_score=score)


@registry.register(
    "update_customer", input_model=UpdateCustomerInput, output_model=UpdateCustomerOutput
)
async def update_customer(inp: UpdateCustomerInput, ctx: ToolContext) -> UpdateCustomerOutput:
    """Patch whitelisted fields on an existing customer."""
    customer = await cust_repo.get(ctx.session, inp.customer_id)
    if customer is None:
        raise ValueError("customer not found")
    updated = await cust_repo.update_fields(ctx.session, customer, inp.fields)
    return UpdateCustomerOutput(customer_id=customer.id, updated_fields=updated)


def _quote_approval(inp: DraftQuoteInput) -> tuple[bool, str | None]:
    line_items = [li.model_dump() for li in inp.line_items]
    _, _, total = quote_repo.compute_totals(line_items, inp.discount_pct)
    return quote_repo.approval_decision(total, inp.discount_pct)


@registry.register(
    "draft_quote",
    input_model=DraftQuoteInput,
    output_model=DraftQuoteOutput,
    approval_fn=_quote_approval,
)
async def draft_quote(inp: DraftQuoteInput, ctx: ToolContext) -> DraftQuoteOutput:
    """Draft a quotation from catalogue line items. Enters as draft/pending_approval."""
    line_items = [li.model_dump(mode="json") for li in inp.line_items]
    quote = await quote_repo.create(
        ctx.session,
        conversation_id=inp.conversation_id,
        customer_id=inp.customer_id,
        lead_id=ctx.lead_id,
        line_items=line_items,
        discount_pct=inp.discount_pct,
        validity_days=inp.validity_days,
    )
    return DraftQuoteOutput(
        quote_id=quote.id,
        status=quote.status,  # "draft" | "pending_approval"
        subtotal_aed=quote.subtotal_aed,
        discount_aed=quote.discount_aed,
        total_aed=quote.total_aed,
        requires_approval=quote.status == "pending_approval",
        approval_reason=quote.approval_reason,
    )


@registry.register(
    "schedule_followup",
    input_model=ScheduleFollowupInput,
    output_model=ScheduleFollowupOutput,
)
async def schedule_followup(inp: ScheduleFollowupInput, ctx: ToolContext) -> ScheduleFollowupOutput:
    """Queue a follow-up touch for a lead (DND-aware)."""
    fu, shifted = await fu_repo.create(
        ctx.session,
        lead_id=inp.lead_id,
        conversation_id=ctx.conversation_id,
        scheduled_at=inp.scheduled_at,
        channel=inp.channel,
        template_id=inp.template_id,
        template_vars=inp.template_vars,
        reason=inp.reason,
    )
    return ScheduleFollowupOutput(
        followup_id=fu.id,
        scheduled_at=fu.scheduled_at,
        status="shifted_to_next_window" if shifted else "scheduled",
    )


@registry.register("search_policy", input_model=SearchPolicyInput, output_model=SearchPolicyOutput)
async def search_policy(inp: SearchPolicyInput, ctx: ToolContext) -> SearchPolicyOutput:
    """RAG retrieval over the policy/pricing KB (pgvector cosine search)."""
    from sme_schemas import PolicyChunk

    from ..embeddings import get_embedder
    from ..repositories import kb as kb_repo

    query_vec = get_embedder().embed_one(inp.query)
    hits = await kb_repo.search(
        ctx.session, embedding=query_vec, namespace=inp.namespace, top_k=inp.top_k
    )
    chunks = [
        PolicyChunk(
            chunk_id=str(c.id), text=c.text, source=c.source, score=round(score, 4)
        )
        for c, score in hits
    ]
    return SearchPolicyOutput(chunks=chunks, no_results=len(chunks) == 0)


@registry.register(
    "handoff_to_human", input_model=HandoffToHumanInput, output_model=HandoffToHumanOutput
)
async def handoff_to_human(inp: HandoffToHumanInput, ctx: ToolContext) -> HandoffToHumanOutput:
    """Escalate the conversation to a human operator (the escape hatch)."""
    esc, position = await esc_repo.create(
        ctx.session,
        conversation_id=inp.conversation_id,
        reason_code=inp.reason_code,
        summary=inp.summary,
        suggested_action=inp.suggested_action,
        urgency=inp.urgency,
    )
    return HandoffToHumanOutput(
        escalation_id=esc.id,
        queued_at=datetime.now(timezone.utc),
        queue_position=position,
    )


# Imported for side effect: registers all six tools on the module-level registry.
ALL_TOOLS = registry.names
