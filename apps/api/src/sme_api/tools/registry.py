"""Tool registry (PRD §4.4 FR-TOOL-2).

A tool is registered with a single decorator carrying its metadata: the Pydantic
input/output schemas, a static `requires_approval` flag, an optional *dynamic*
approval predicate (e.g. draft_quote only needs approval above a discount/total),
and a per-day rate limit. The orchestrator queries this registry at runtime; no
agent code writes to the DB outside a registered tool (FR-TOOL-1).
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class ToolContext:
    """Everything a tool handler needs beyond its validated arguments."""

    session: AsyncSession
    conversation_id: uuid.UUID
    customer_id: uuid.UUID | None
    lead_id: uuid.UUID | None
    turn_id: uuid.UUID
    trace_id: str
    customer_phone: str | None = None


Handler = Callable[[BaseModel, ToolContext], Awaitable[BaseModel]]
ApprovalFn = Callable[[BaseModel], tuple[bool, str | None]]


@dataclass
class ToolSpec:
    name: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    handler: Handler
    description: str = ""
    requires_approval: bool = False
    approval_fn: ApprovalFn | None = None
    rate_limit_per_day: int = 100

    def needs_approval(self, args: BaseModel) -> tuple[bool, str | None]:
        if self.requires_approval:
            return True, "requires_approval"
        if self.approval_fn is not None:
            return self.approval_fn(args)
        return False, None


@dataclass
class ToolRegistry:
    _tools: dict[str, ToolSpec] = field(default_factory=dict)

    def register(
        self,
        name: str,
        *,
        input_model: type[BaseModel],
        output_model: type[BaseModel],
        requires_approval: bool = False,
        approval_fn: ApprovalFn | None = None,
        rate_limit_per_day: int = 100,
    ) -> Callable[[Handler], Handler]:
        def deco(fn: Handler) -> Handler:
            self._tools[name] = ToolSpec(
                name=name,
                input_model=input_model,
                output_model=output_model,
                handler=fn,
                description=(fn.__doc__ or "").strip(),
                requires_approval=requires_approval,
                approval_fn=approval_fn,
                rate_limit_per_day=rate_limit_per_day,
            )
            return fn

        return deco

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)

    def describe(self) -> list[dict[str, Any]]:
        """Runtime-queryable catalogue (used to build the LLM tool prompt)."""
        return [
            {
                "name": s.name,
                "description": s.description,
                "requires_approval": s.requires_approval or s.approval_fn is not None,
                "input_schema": s.input_model.model_json_schema(),
            }
            for s in self._tools.values()
        ]


# Module-level singleton; tool handlers register onto it at import time.
registry = ToolRegistry()
