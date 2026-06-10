"""The LangGraph agent state machine (PRD §5.1).

Flow:
    classify ─▶ (early exit) ─▶ finalize
       └─▶ plan ─▶ guard ─▶ (escalate?) ─▶ escalate ─▶ finalize
                          └─▶ tool_dispatch ─▶ (replan? / escalate? / done) ─▶ finalize

State is explicit and persisted on every transition (tool writes land in the
shared session), which is what makes the turn replayable from tool_call_logs.
"""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone

from langgraph.graph import END, StateGraph
from sme_schemas import AgentTurn, ProposedTurn
from sqlalchemy.ext.asyncio import AsyncSession

from ..embeddings import get_embedder
from ..llm.base import LLMClient, LLMMessage
from ..observability import span
from ..repositories import kb as kb_repo
from ..tools.dispatch import dispatch
from ..tools.registry import ToolContext, ToolRegistry
from . import guards
from .prompts import build_plan_system
from .state import AgentState

MAX_TOOL_CALLS_PER_TURN = 10  # PRD §5.3 rate limit
HANDOFF_NOTICE = "Thanks — a member of our team will follow up with you shortly."

# Human-readable labels for the persisted trace (one per LangGraph node).
_NODE_LABELS = {
    "classify": "Classify intent",
    "retrieve": "Retrieve (RAG)",
    "plan": "Plan",
    "guard": "Guard",
    "tool_dispatch": "Act · tool dispatch",
    "escalate": "Escalate",
    "finalize": "Finalize",
}


class AgentGraph:
    """Builds and runs the per-turn state machine. One instance per turn (it holds
    the turn's DB session)."""

    def __init__(self, session: AsyncSession, llm: LLMClient, registry: ToolRegistry):
        self.session = session
        self.llm = llm
        self.registry = registry
        self.app = self._build()

    def _build(self):
        g = StateGraph(AgentState)
        # Each node is wrapped in a timer that records its real duration + the
        # facts it produced into state["trace_steps"] (persisted to agent_turns).
        g.add_node("classify", self._traced("classify", self.classify))
        g.add_node("retrieve", self._traced("retrieve", self.retrieve))
        g.add_node("plan", self._traced("plan", self.plan))
        g.add_node("guard", self._traced("guard", self.guard))
        g.add_node("tool_dispatch", self._traced("tool_dispatch", self.tool_dispatch))
        g.add_node("escalate", self._traced("escalate", self.escalate))
        g.add_node("finalize", self._traced("finalize", self.finalize))

        g.set_entry_point("classify")
        g.add_conditional_edges(
            "classify", lambda s: "finalize" if s.get("early_exit") else "retrieve"
        )
        g.add_edge("retrieve", "plan")
        g.add_edge("plan", "guard")
        g.add_conditional_edges(
            "guard", lambda s: "escalate" if s.get("escalate") else "tool_dispatch"
        )
        g.add_conditional_edges("tool_dispatch", self._after_dispatch)
        g.add_edge("escalate", "finalize")
        g.add_edge("finalize", END)
        return g.compile()

    # ── trace capture ───────────────────────────────────────────────────────

    def _traced(self, name: str, fn):
        """Wrap a node so each invocation records a real, timed trace step. The
        step is appended via the operator.add reducer on state["trace_steps"]."""

        async def wrapped(state: AgentState) -> dict:
            t0 = time.monotonic()
            result = await fn(state) or {}
            ms = int((time.monotonic() - t0) * 1000)
            step = self._build_step(name, ms, state, result)
            return {**result, "trace_steps": [step]}

        return wrapped

    @staticmethod
    def _build_step(node: str, ms: int, state: AgentState, result: dict) -> dict:
        """Distill the node's real outcome into a persisted step record. Reads the
        node's freshly-returned ``result`` first, falling back to prior ``state``."""
        label = _NODE_LABELS.get(node, node)
        status, detail, meta = "ok", "", {}

        if node == "classify":
            intent = result.get("intent")
            if result.get("early_exit"):
                status = "blocked" if intent == "spam" else "ok"
                detail = f"Early exit · {intent}."
                meta["intent"] = intent
            else:
                detail = "Inbound linked; not opt-out/spam — proceed to retrieval."
        elif node == "retrieve":
            chunks = result.get("kb_chunks", [])
            cites = sorted({c.get("source") for c in chunks if c.get("source")})
            detail = (
                f"Grounded on {len(chunks)} KB snippet(s)."
                if chunks
                else "No KB match; planner answers without grounding."
            )
            meta.update(cites=cites, chunks=len(chunks))
        elif node == "plan":
            turn = result.get("turn")
            if turn is None:
                status = "error"
                detail = "Planner failed to emit a valid turn → escalate."
            else:
                conf = float(turn.confidence)
                detail = (
                    f"intent={turn.intent} · confidence={conf:.2f} · "
                    f"{len(turn.tool_calls)} tool call(s)."
                )
                meta.update(
                    confidence=round(conf, 3),
                    intent=turn.intent,
                    tool_calls=[c.tool_name for c in turn.tool_calls],
                )
        elif node == "guard":
            escalate = bool(result.get("escalate"))
            reason = result.get("escalation_reason")
            if escalate:
                status = "blocked"
                detail = f"Held: {(reason or 'policy').replace('_', ' ')} → human review."
            else:
                detail = "Passed — no policy violation. Enforced as code; the LLM cannot override."
            meta.update(escalate=escalate, reason=reason)
        elif node == "tool_dispatch":
            results = result.get("tool_results", [])
            held = any(
                isinstance(r.output, dict) and r.output.get("requires_approval") for r in results
            )
            status = "blocked" if held else "ok"
            detail = (
                ", ".join(f"{r.tool_name}={r.status}" for r in results) or "no tool calls"
            )
            meta["tools"] = [{"name": r.tool_name, "status": r.status} for r in results]
        elif node == "escalate":
            reason = state.get("escalation_reason") or result.get("escalation_reason")
            status = "blocked"
            detail = f"handoff_to_human · {(reason or 'low_confidence').replace('_', ' ')}."
            meta["reason"] = reason
        elif node == "finalize":
            mt = result.get("final_message_type") or state.get("final_message_type") or "text"
            detail = f"Outbound persisted · {mt}."
            meta["message_type"] = mt

        return {
            "node": node,
            "label": label,
            "ms": ms,
            "status": status,
            "detail": detail,
            "meta": meta,
        }

    # ── nodes ──────────────────────────────────────────────────────────────

    async def classify(self, state: AgentState) -> dict:
        text = state["inbound_text"]
        if guards.detect_opt_out(text):
            return {
                "early_exit": True,
                "intent": "opt_out",
                "opted_out": True,
                "final_reply": "You've been unsubscribed. We won't message you again.",
                "final_message_type": "system_notice",
            }
        if guards.detect_spam(text):
            # Spam terminates early with no outbound reply.
            return {"early_exit": True, "intent": "spam", "final_reply": None}
        return {}

    async def retrieve(self, state: AgentState) -> dict:
        """Ground the turn: pull the most relevant KB snippets for the inbound
        message so the planner answers pricing/policy from facts, not guesses."""
        try:
            with span("kb.retrieve", trace_id=state["trace_id"]):
                vec = get_embedder().embed_one(state["inbound_text"])
                hits = await kb_repo.search(self.session, embedding=vec, top_k=4)
        except Exception:  # noqa: BLE001 - retrieval failure must not break the turn
            return {"kb_chunks": []}
        # Keep only reasonably-relevant snippets.
        chunks = [
            {"text": c.text, "source": c.source, "score": round(score, 3)}
            for c, score in hits
            if score > 0.15
        ]
        return {"kb_chunks": chunks}

    async def plan(self, state: AgentState) -> dict:
        context = {
            "conversation_id": state["conversation_id"],
            "customer_id": state.get("customer_id"),
            "customer_phone": state.get("customer_phone"),
            "lead_exists": state.get("lead_exists", False),
            "known": state.get("known", {}),
            "kb": state.get("kb_chunks", []),
        }
        system = build_plan_system(context, self.registry.describe())
        messages = [LLMMessage(role=m["role"], content=m["content"]) for m in state["history"]]

        # Feed back prior schema errors on a retry so the model can correct them.
        for err in state.get("schema_errors", []):
            messages.append(
                LLMMessage(role="user", content=f"[system] Previous tool call invalid: {err}")
            )

        proposed = None
        last_err = None
        for attempt in range(2):  # one retry on invalid structured output, then escalate
            try:
                with span("llm.plan", trace_id=state["trace_id"], provider=self.llm.name):
                    proposed, _usage = await self.llm.generate_structured(
                        system=system, messages=messages, response_model=ProposedTurn
                    )
                break
            except Exception as e:  # noqa: BLE001
                last_err = str(e)
                if attempt == 0:
                    # Feed the error back so the retry can correct invalid values
                    # (e.g. an off-enum intent or tool_name).
                    messages.append(
                        LLMMessage(
                            role="user",
                            content=(
                                "[system] Your previous response was invalid: "
                                f"{last_err[:300]}. Re-emit using only allowed values."
                            ),
                        )
                    )

        if proposed is None:
            return {
                "turn": None,
                "escalate": True,
                "escalation_reason": "repeated_tool_failure",
                "guard_summary": f"Planner failed to produce a valid turn: {last_err}",
            }

        # The orchestrator owns conversation_id + generated_at (never the model).
        turn = AgentTurn.from_proposed(
            proposed,
            conversation_id=uuid.UUID(state["conversation_id"]),
            generated_at=datetime.now(timezone.utc),
        )
        return {"turn": turn, "intent": turn.intent, "confidence": turn.confidence}

    async def guard(self, state: AgentState) -> dict:
        turn = state.get("turn")
        if turn is None:
            return {"escalate": True}
        decision = guards.evaluate(turn, last_message=state["inbound_text"], registry=self.registry)
        return {
            "escalate": decision.escalate,
            "escalation_reason": decision.reason,
            "guard_summary": decision.summary,
        }

    @staticmethod
    def _inject_ambient(tool_name: str, args: dict, ctx: ToolContext) -> dict:
        """Force trusted ambient fields into tool args (ids + phone), overriding
        anything the model supplied. This both fixes reliability (the LLM never has
        to fabricate UUIDs) and is a security control (it cannot target another
        conversation/customer)."""
        a = dict(args)
        cid = str(ctx.conversation_id)
        if tool_name in ("create_lead", "draft_quote", "handoff_to_human"):
            a["conversation_id"] = cid
        if tool_name in ("update_customer", "draft_quote") and ctx.customer_id:
            a["customer_id"] = str(ctx.customer_id)
        if tool_name == "create_lead" and ctx.customer_phone:
            a["phone"] = ctx.customer_phone
        if tool_name == "schedule_followup" and ctx.lead_id:
            a["lead_id"] = str(ctx.lead_id)
        return a

    async def tool_dispatch(self, state: AgentState) -> dict:
        turn = state["turn"]
        ctx = ToolContext(
            session=self.session,
            conversation_id=uuid.UUID(state["conversation_id"]),
            customer_id=uuid.UUID(state["customer_id"]) if state.get("customer_id") else None,
            lead_id=uuid.UUID(state["lead_id"]) if state.get("lead_id") else None,
            turn_id=uuid.UUID(state["turn_id"]),
            trace_id=state["trace_id"],
            customer_phone=state.get("customer_phone"),
        )

        results = []
        schema_errors = []
        seen: set[str] = set()
        failures = 0
        new_lead_id = state.get("lead_id")

        for call in turn.tool_calls[:MAX_TOOL_CALLS_PER_TURN]:
            args = self._inject_ambient(call.tool_name, call.arguments, ctx)
            key = f"{call.tool_name}:{json.dumps(args, sort_keys=True, default=str)}"
            if key in seen:  # loop detection (PRD §5.3): reject identical repeat
                continue
            seen.add(key)

            res = await dispatch(self.registry, call.tool_name, args, ctx)
            results.append(res)
            if res.status == "schema_error":
                schema_errors.append(f"{call.tool_name}: {res.error}")
            elif res.status == "runtime_error":
                failures += 1
            elif res.ok and call.tool_name == "create_lead" and res.output:
                new_lead_id = res.output["lead_id"]
                ctx.lead_id = uuid.UUID(new_lead_id)

        # A draft quote that came back pending_approval raises an approval task
        # for the owner — but does NOT pause the conversation (the customer keeps
        # their draft and the agent continues). This is the approval-queue entry.
        for res in list(results):
            if (
                res.tool_name == "draft_quote"
                and res.ok
                and res.output
                and res.output.get("requires_approval")
            ):
                qid = res.output.get("quote_id")
                handoff = await dispatch(
                    self.registry,
                    "handoff_to_human",
                    {
                        "conversation_id": state["conversation_id"],
                        "reason_code": "discount_exceeds_policy",
                        "summary": (
                            f"Quote {qid} needs approval "
                            f"({res.output.get('approval_reason')}); total "
                            f"AED {res.output.get('total_aed')}."
                        ),
                        "urgency": "normal",
                    },
                    ctx,
                )
                results.append(handoff)

        # Always reset schema_errors/replan to THIS run's outcome so a clean
        # re-dispatch can't be re-routed on a stale value (which would loop).
        out = {
            "tool_results": results,
            "lead_id": new_lead_id,
            "schema_errors": schema_errors,
            "replan": False,
        }
        if failures >= 3:
            out.update(escalate=True, escalation_reason="repeated_tool_failure")
        elif schema_errors and state.get("retries", 0) < 1:
            out.update(replan=True, retries=state.get("retries", 0) + 1)
        elif schema_errors:  # retry budget exhausted, still invalid
            out.update(escalate=True, escalation_reason="repeated_tool_failure")
        return out

    def _after_dispatch(self, state: AgentState) -> str:
        if state.get("escalate"):
            return "escalate"
        if state.get("replan"):
            return "plan"
        return "finalize"

    async def escalate(self, state: AgentState) -> dict:
        reason = state.get("escalation_reason") or "low_confidence"
        summary = state.get("guard_summary") or (
            f"Escalated ({reason}) on message: {state['inbound_text'][:200]}"
        )
        summary = summary if len(summary) >= 20 else (summary + " — needs human review.")
        ctx = ToolContext(
            session=self.session,
            conversation_id=uuid.UUID(state["conversation_id"]),
            customer_id=uuid.UUID(state["customer_id"]) if state.get("customer_id") else None,
            lead_id=uuid.UUID(state["lead_id"]) if state.get("lead_id") else None,
            turn_id=uuid.UUID(state["turn_id"]),
            trace_id=state["trace_id"],
            customer_phone=state.get("customer_phone"),
        )
        # Invoke handoff_to_human through the dispatcher so it is logged + traced.
        handoff = await dispatch(
            self.registry,
            "handoff_to_human",
            {
                "conversation_id": state["conversation_id"],
                "reason_code": reason,
                "summary": summary,
                "urgency": "high" if reason in ("complaint", "refund_request") else "normal",
            },
            ctx,
        )
        return {
            "escalated": True,
            "tool_results": [*state.get("tool_results", []), handoff],
            "final_reply": HANDOFF_NOTICE,
            "final_message_type": "system_notice",
        }

    async def finalize(self, state: AgentState) -> dict:
        if state.get("final_reply") is not None or state.get("early_exit"):
            return {}  # reply already set (escalation / opt-out / spam)
        turn = state.get("turn")
        reply = turn.customer_reply if turn else HANDOFF_NOTICE
        # The draft reply is plain text ("a quote is being prepared"). The rendered
        # quote_card is delivered only when the quote is approved + sent (Sprint 4).
        return {"final_reply": reply, "final_message_type": "text"}

    async def run(self, state: AgentState) -> AgentState:
        # Low recursion limit: a healthy turn is classify→plan→guard→dispatch
        # (→ at most one replan) →finalize. Anything more is a bug, not a feature.
        return await self.app.ainvoke(state, config={"recursion_limit": 12})
