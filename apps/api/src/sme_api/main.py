"""FastAPI application factory.

Wires logging, CORS (for the Next.js dashboard during local dev), and routers.
Datastore connections and the agent orchestrator are added in later sprints.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .api import conversations, customers, escalations, health, leads, metrics, ws
from .config import get_settings
from .logging import configure_logging, get_logger


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    log = get_logger("app")

    app = FastAPI(
        title="SME AI Operations Agent API",
        version=__version__,
        description="WhatsApp-native AI agent + lightweight CRM for UAE SMEs.",
    )

    # Local dev only: the Next.js dev server runs on :3000.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(customers.router)
    app.include_router(conversations.router)
    app.include_router(leads.router)
    app.include_router(escalations.router)
    app.include_router(metrics.router)
    app.include_router(ws.router)

    log.info("app.startup", env=settings.app_env, llm_provider=settings.llm_provider)
    return app


app = create_app()
