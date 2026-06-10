"""Health + liveness/readiness and a hello-world LLM demo endpoint."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from .. import __version__
from ..config import get_settings
from ..llm import LLMMessage, get_llm_client
from ..observability import new_trace_id, span

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    version: str
    env: str
    llm_provider: str
    langfuse_enabled: bool


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness + a snapshot of how the service is configured."""
    s = get_settings()
    return HealthResponse(
        status="ok",
        version=__version__,
        env=s.app_env,
        llm_provider=s.llm_provider,
        langfuse_enabled=s.langfuse_enabled,
    )


class LLMPingResponse(BaseModel):
    trace_id: str
    provider: str
    reply: str
    input_tokens: int
    output_tokens: int


@router.get("/api/v1/llm/ping", response_model=LLMPingResponse)
async def llm_ping() -> LLMPingResponse:
    """Hello-world LLM call — proves the provider adapter + tracing are wired
    (Sprint 1 DoD). Runs on the mock provider with no API key."""
    client = get_llm_client()
    trace_id = new_trace_id()
    with span("llm.ping", trace_id=trace_id, provider=client.name):
        text, usage = await client.generate_text(
            system="You are a helpful messaging assistant for a Dubai SME.",
            messages=[LLMMessage(role="user", content="Hello!")],
        )
    return LLMPingResponse(
        trace_id=trace_id,
        provider=client.name,
        reply=text,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
    )
