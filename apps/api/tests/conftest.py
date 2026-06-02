"""Test fixtures: an isolated Postgres test database with a fresh schema.

We point the app's *global* engine/sessionmaker at a dedicated `sme_test`
database so both request-scoped sessions (via get_session) and the agent runner
(via get_sessionmaker) hit the same isolated DB. Everything is function-scoped so
each test runs on its own event loop with its own engine — asyncpg connections
are bound to the loop that created them.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import sme_api.db.base as dbbase
from sme_api.config import get_settings
from sme_api.db.base import Base
from sme_api.main import app

_base_url = get_settings().database_url
TEST_DB = "sme_test"
TEST_URL = _base_url.rsplit("/", 1)[0] + f"/{TEST_DB}"
ADMIN_URL = _base_url

_TABLES = (
    "customers, conversations, messages, leads, quotes, followups, "
    "escalation_events, tool_call_logs, audit_logs, users"
)


@pytest.fixture(autouse=True)
def _force_mock_llm(monkeypatch):
    """Tests always run on the deterministic mock provider, regardless of what
    .env sets (env vars override the dotenv file in pydantic-settings). Clearing
    the caches makes get_settings()/get_llm_client() re-read per test."""
    from sme_api.config import get_settings
    from sme_api.llm import get_llm_client

    monkeypatch.setenv("LLM_PROVIDER", "mock")
    get_settings.cache_clear()
    get_llm_client.cache_clear()
    yield
    get_settings.cache_clear()
    get_llm_client.cache_clear()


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
async def db_factory():
    await _ensure_test_db()
    engine = create_async_engine(TEST_URL)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))  # for kb_chunks
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text(f"TRUNCATE {_TABLES}, kb_chunks RESTART IDENTITY CASCADE"))
    factory = async_sessionmaker(engine, expire_on_commit=False)

    # Redirect the app's global engine/sessionmaker to the test DB.
    orig = (dbbase._engine, dbbase._sessionmaker)
    dbbase._engine, dbbase._sessionmaker = engine, factory
    yield factory
    dbbase._engine, dbbase._sessionmaker = orig
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_factory):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def db(db_factory):
    async with db_factory() as session:
        yield session
