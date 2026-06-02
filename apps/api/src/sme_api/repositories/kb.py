"""Knowledge-base repository — pgvector cosine retrieval (PRD §5.5.5)."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import KbChunk


async def clear(session: AsyncSession) -> None:
    await session.execute(delete(KbChunk))


async def add_chunk(
    session: AsyncSession,
    *,
    namespace: str,
    source: str,
    chunk_index: int,
    text: str,
    embedding: list[float],
    extra: dict | None = None,
) -> KbChunk:
    chunk = KbChunk(
        namespace=namespace,
        source=source,
        chunk_index=chunk_index,
        text=text,
        embedding=embedding,
        extra=extra,
    )
    session.add(chunk)
    return chunk


async def search(
    session: AsyncSession,
    *,
    embedding: list[float],
    namespace: str | None = None,
    top_k: int = 4,
) -> list[tuple[KbChunk, float]]:
    """Return (chunk, score) ordered by cosine similarity (score = 1 - distance)."""
    distance = KbChunk.embedding.cosine_distance(embedding).label("distance")
    stmt = select(KbChunk, distance)
    if namespace:
        stmt = stmt.where(KbChunk.namespace == namespace)
    stmt = stmt.order_by(distance.asc()).limit(top_k)
    rows = (await session.execute(stmt)).all()
    return [(chunk, 1.0 - float(dist)) for chunk, dist in rows]


async def count(session: AsyncSession) -> int:
    from sqlalchemy import func

    return int(await session.scalar(select(func.count()).select_from(KbChunk)) or 0)
