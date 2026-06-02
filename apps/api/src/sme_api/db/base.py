"""Async SQLAlchemy engine, session, and the declarative Base (PRD §9).

Every table gets a UUID primary key and created_at/updated_at audit timestamps via
`TimestampMixin`, matching the PRD's "audit fields on every table" note.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from ..config import get_settings

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "db", ""}


def prepare_async_dsn(url: str) -> tuple[str, dict]:
    """Normalise a Postgres URL for asyncpg.

    Managed providers (Neon, Supabase) hand out libpq-style URLs with
    `?sslmode=require&channel_binding=require`, which asyncpg does not understand.
    We strip those params and enable TLS via connect_args for any non-local host.
    Returns (clean_url, connect_args)."""
    parts = urlsplit(url)
    q = dict(parse_qsl(parts.query))
    sslmode = q.pop("sslmode", None)
    q.pop("channel_binding", None)
    clean = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(q), parts.fragment))

    host = parts.hostname or ""
    needs_ssl = sslmode in ("require", "verify-ca", "verify-full") or host not in _LOCAL_HOSTS
    return clean, ({"ssl": True} if needs_ssl else {})


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UUIDMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


# Engine/session are created lazily so importing models never requires a live DB
# (tests and Alembic import models without connecting).
_engine = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def get_engine():
    global _engine
    if _engine is None:
        dsn, connect_args = prepare_async_dsn(get_settings().database_url)
        _engine = create_async_engine(dsn, pool_pre_ping=True, connect_args=connect_args)
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        _sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _sessionmaker


async def get_session() -> AsyncSession:  # type: ignore[misc]
    """FastAPI dependency: yields a session, commits on success, rolls back on error."""
    sm = get_sessionmaker()
    async with sm() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
