"""Tool dispatcher — the single chokepoint where a requested tool call becomes a
validated, approval-gated, traced, logged DB effect (PRD §4.4).

Every dispatch writes exactly one `ToolCallLog` row with the outcome, so the
conversation is replayable from the log alone (TG-3).
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from ..db.models import ToolCallLog
from ..observability import span
from .registry import ToolContext, ToolRegistry

DEFAULT_TIMEOUT_S = 8.0  # FR-TOOL-5


@dataclass
class DispatchResult:
    tool_name: str
    status: str  # success | schema_error | runtime_error | requires_approval | unknown_tool
    output: dict[str, Any] | None = None
    error: str | None = None
    approval_reason: str | None = None

    @property
    def ok(self) -> bool:
        return self.status == "success"


async def dispatch(
    registry: ToolRegistry,
    tool_name: str,
    arguments: dict[str, Any],
    ctx: ToolContext,
    *,
    timeout_s: float = DEFAULT_TIMEOUT_S,
) -> DispatchResult:
    spec = registry.get(tool_name)
    if spec is None:
        await _log(ctx, tool_name, arguments, status="runtime_error", error="unknown_tool")
        return DispatchResult(tool_name, "unknown_tool", error="unknown_tool")

    # 1. Schema validation — malformed calls die here, never reach the handler.
    try:
        validated = spec.input_model.model_validate(arguments)
    except ValidationError as e:
        msg = _short_validation_error(e)
        await _log(ctx, tool_name, arguments, status="schema_error", error=msg)
        return DispatchResult(tool_name, "schema_error", error=msg)

    # 2. Statically-blocked tools (e.g. a future process_refund) never execute
    #    autonomously — they are queued for a human. In v1 none of the six tools
    #    are statically blocked: draft_quote's approval is *status-based* (the
    #    draft is created as pending_approval and the SEND is gated in Sprint 4),
    #    and the guard layer separately escalates the turn. So we only hard-block
    #    on the static flag here.
    if spec.requires_approval:
        await _log(ctx, tool_name, arguments, status="requires_approval", requires_approval=True)
        return DispatchResult(tool_name, "requires_approval", approval_reason="requires_approval")

    # 3. Execute with a timeout; trace + time it.
    start = time.perf_counter()
    try:
        with span(f"tool.{tool_name}", trace_id=ctx.trace_id):
            output = await asyncio.wait_for(spec.handler(validated, ctx), timeout=timeout_s)
        out_dict = output.model_dump(mode="json")
        duration = int((time.perf_counter() - start) * 1000)
        # Surface a status-based approval need (draft_quote) onto the log row.
        await _log(
            ctx,
            tool_name,
            arguments,
            status="success",
            output=out_dict,
            duration_ms=duration,
            requires_approval=bool(out_dict.get("requires_approval")),
        )
        return DispatchResult(tool_name, "success", output=out_dict)
    except TimeoutError:
        duration = int((time.perf_counter() - start) * 1000)
        await _log(
            ctx, tool_name, arguments, status="runtime_error", error="timeout", duration_ms=duration
        )
        return DispatchResult(tool_name, "runtime_error", error="timeout")
    except Exception as e:  # noqa: BLE001 - any handler failure is a tool runtime error
        duration = int((time.perf_counter() - start) * 1000)
        await _log(
            ctx, tool_name, arguments, status="runtime_error", error=str(e), duration_ms=duration
        )
        return DispatchResult(tool_name, "runtime_error", error=str(e))


def _short_validation_error(e: ValidationError) -> str:
    parts = []
    for err in e.errors()[:3]:
        loc = ".".join(str(p) for p in err["loc"])
        parts.append(f"{loc}: {err['msg']}")
    return "; ".join(parts)


async def _log(
    ctx: ToolContext,
    tool_name: str,
    arguments: dict[str, Any],
    *,
    status: str,
    output: dict[str, Any] | None = None,
    error: str | None = None,
    duration_ms: int | None = None,
    requires_approval: bool = False,
) -> None:
    ctx.session.add(
        ToolCallLog(
            conversation_id=ctx.conversation_id,
            turn_id=ctx.turn_id,
            tool_name=tool_name,
            arguments=arguments,
            output=output,
            status=status,
            error_message=error,
            duration_ms=duration_ms,
            requires_approval=requires_approval,
            trace_id=ctx.trace_id,
        )
    )
    await ctx.session.flush()
