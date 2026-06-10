"""FastAPI application factory.

Wires logging, CORS (for the Next.js dashboard during local dev), routers, and a
background follow-up scheduler started via the lifespan.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .api import (
    console,
    conversations,
    customers,
    escalations,
    followups,
    health,
    leads,
    metrics,
    quotes,
    ws,
)
from .config import get_settings
from .logging import configure_logging, get_logger
from .services.scheduler import followup_loop


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    log = get_logger("app")
    if get_settings().seed_on_start:
        from .services.seeding import seed_if_empty

        try:
            if await seed_if_empty():
                log.info("seed.on_start.done")
        except Exception as e:  # noqa: BLE001 - seeding must not block startup
            log.error("seed.on_start.failed", error=str(e))
    task = asyncio.create_task(followup_loop(interval_seconds=30))
    log.info("scheduler.started")
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    log = get_logger("app")

    app = FastAPI(
        title="OpsPilot API",
        version=__version__,
        description="OpsPilot — an AI customer operations agent for SMEs: typed tool-calls, "
        "policy-as-code guardrails, human-in-the-loop approval, traced and CI-evaluated.",
        lifespan=lifespan,
    )

    # Allowed origins come from settings (localhost in dev, the Vercel URL in prod).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(customers.router)
    app.include_router(conversations.router)
    app.include_router(leads.router)
    app.include_router(quotes.router)
    app.include_router(followups.router)
    app.include_router(escalations.router)
    app.include_router(metrics.router)
    app.include_router(console.router)
    app.include_router(ws.router)

    log.info("app.startup", env=settings.app_env, llm_provider=settings.llm_provider)
    return app


app = create_app()
