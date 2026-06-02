"""Structured JSON logging (PRD §6.5).

Logs go to stdout as JSON so they're machine-parseable in any host. Every log
line can carry a `trace_id` to correlate with Langfuse traces and tool-call logs.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog

from .util import mask_pii

# Structural log keys that never carry customer PII (and shouldn't be rewritten).
_SKIP_MASK_KEYS = {"timestamp", "level", "logger", "func_name", "lineno"}


def _pii_masking_processor(_logger: Any, _method: str, event_dict: dict) -> dict:
    """Mask phone/email in string log values (PRD §6.3)."""
    for k, v in event_dict.items():
        if k not in _SKIP_MASK_KEYS and isinstance(v, str):
            event_dict[k] = mask_pii(v)
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=level.upper())

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            _pii_masking_processor,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level.upper())),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
