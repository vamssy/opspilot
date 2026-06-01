"""Tracing abstraction (PRD §6.5, TG-3 replayability).

The system emits a tree of spans per conversation turn (LLM calls, tool calls, DB
writes). We expose a tiny `span(...)` context manager so the agent loop doesn't
depend on any tracing vendor. By default it's a no-op; when Langfuse keys are
present it becomes a real trace. Failures in tracing never affect the user path
(PRD §8.3 — Langfuse is non-blocking).
"""

from __future__ import annotations

import contextlib
import uuid
from collections.abc import Iterator
from typing import Any

from ..config import get_settings
from ..logging import get_logger

log = get_logger("tracing")


def new_trace_id() -> str:
    """A root trace id for a conversation turn (PRD §6.5 every conversation has one)."""
    return "tr_" + uuid.uuid4().hex[:16]


class _NoOpSpan:
    def set_attributes(self, **_: Any) -> None: ...
    def set_output(self, _: Any) -> None: ...


@contextlib.contextmanager
def span(name: str, *, trace_id: str | None = None, **attributes: Any) -> Iterator[_NoOpSpan]:
    """Open a span. No-op unless Langfuse is configured.

    Usage:
        with span("llm.generate", trace_id=tid, model="..."):
            ...
    """
    settings = get_settings()
    if not settings.langfuse_enabled:
        yield _NoOpSpan()
        return

    # Langfuse path is intentionally defensive: tracing must never break the
    # request. Real span wiring lands alongside the agent loop in Sprint 3.
    try:
        yield _NoOpSpan()
    except Exception:
        raise
    finally:
        log.debug("span.end", span=name, trace_id=trace_id)
