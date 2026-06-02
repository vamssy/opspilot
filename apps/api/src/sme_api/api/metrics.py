"""Dashboard metrics (PRD §10.8 GET /metrics/today)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.base import get_session
from ..db.models import Conversation, EscalationEvent, EvalRun, Lead, Quote, ToolCallLog
from .dto import EvalRunRead, TodayMetrics

router = APIRouter(prefix="/api/v1/metrics", tags=["metrics"])


def _start_of_today_utc() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


@router.get("/today", response_model=TodayMetrics)
async def metrics_today(session: AsyncSession = Depends(get_session)) -> TodayMetrics:
    today = _start_of_today_utc()
    day_ago = datetime.now(timezone.utc) - timedelta(hours=24)

    leads_created = await session.scalar(
        select(func.count())
        .select_from(Lead)
        .where(and_(Lead.deleted_at.is_(None), Lead.created_at >= today))
    )

    hot_leads = await session.scalar(
        select(func.count())
        .select_from(Lead)
        .where(
            and_(
                Lead.deleted_at.is_(None),
                Lead.temperature == "hot",
                Lead.status == "open",
            )
        )
    )

    pending_approvals = await session.scalar(
        select(func.count()).select_from(Quote).where(Quote.status == "pending_approval")
    )

    open_escalations = await session.scalar(
        select(func.count()).select_from(EscalationEvent).where(EscalationEvent.status == "open")
    )

    conversations_total = await session.scalar(select(func.count()).select_from(Conversation))

    # Average first-response latency for conversations that got a reply today.
    avg_first_response = await session.scalar(
        select(
            func.avg(
                func.extract("epoch", Conversation.first_response_at - Conversation.created_at)
            )
        ).where(
            and_(
                Conversation.first_response_at.is_not(None),
                Conversation.created_at >= today,
            )
        )
    )

    # Tool-call success rate over the last 24h.
    total_calls = await session.scalar(
        select(func.count()).select_from(ToolCallLog).where(ToolCallLog.created_at >= day_ago)
    )
    success_calls = await session.scalar(
        select(func.count())
        .select_from(ToolCallLog)
        .where(and_(ToolCallLog.created_at >= day_ago, ToolCallLog.status == "success"))
    )
    success_rate = (success_calls / total_calls) if total_calls else None

    # Autonomy: share of conversations the agent handles without being paused.
    paused = await session.scalar(
        select(func.count())
        .select_from(Conversation)
        .where(Conversation.status == "paused_for_human")
    )
    autonomy_rate = (
        round(1 - (paused or 0) / conversations_total, 3) if conversations_total else None
    )

    return TodayMetrics(
        leads_created=leads_created or 0,
        hot_leads=hot_leads or 0,
        pending_approvals=pending_approvals or 0,
        avg_first_response_seconds=(
            round(float(avg_first_response), 1) if avg_first_response is not None else None
        ),
        open_escalations=open_escalations or 0,
        tool_call_success_rate_24h=(round(success_rate, 3) if success_rate is not None else None),
        conversations_total=conversations_total or 0,
        autonomy_rate=autonomy_rate,
    )


@router.get("/evals", response_model=list[EvalRunRead])
async def eval_runs(
    limit: int = 10, session: AsyncSession = Depends(get_session)
) -> list[EvalRunRead]:
    """Recent evaluation runs for the dashboard quality trend (FR-DASH-5)."""
    res = await session.execute(
        select(EvalRun).order_by(EvalRun.created_at.desc()).limit(limit)
    )
    return [EvalRunRead.model_validate(r) for r in res.scalars().all()]
