"""Test fixtures: an isolated Postgres test database with a fresh schema.

We use a dedicated `sme_test` database. Everything is function-scoped so each
test runs on its own event loop with its own engine — asyncpg connections are
bound to the loop that created them, so sharing a session-scoped engine across
per-test loops triggers "another operation in progress". Function scope avoids
that entirely; the per-test create_all/TRUNCATE overhead is negligible here.

The FastAPI `get_session` dependency is overridden onto the test DB and an httpx
AsyncClient drives the ASGI app in-process.
"""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sme_api.config import get_settings
from sme_api.db.base import Base, get_session
from sme_api.main import app

_base_url = get_settings().database_url
TEST_DB = "sme_test"
TEST_URL = _base_url.rsplit("/", 1)[0] + f"/{TEST_DB}"
ADMIN_URL = _base_url  # connects to the default db to issue CREATE DATABASE

_TABLES = (
    "customers, conversations, messages, leads, quotes, followups, "
    "escalation_events, tool_call_logs, audit_logs, users"
)


async def _ensure_test_db() -> None:
    admin = create_async_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": TEST_DB}
        )
        if not exists:
            await conn.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    await admin.dispose()


@pytest_asyncio.fixture
async def client():
    await _ensure_test_db()
    engine = create_async_engine(TEST_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text(f"TRUNCATE {_TABLES} RESTART IDENTITY CASCADE"))

    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def _override_get_session():
        async with factory() as s:
            try:
                yield s
                await s.commit()
            except Exception:
                await s.rollback()
                raise

    app.dependency_overrides[get_session] = _override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    await engine.dispose()
