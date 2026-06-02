"""Alembic environment — async engine, URL + metadata sourced from the app."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy.pool import NullPool

# Import models so their tables register on Base.metadata for autogenerate.
import sme_api.db.models  # noqa: F401
from sme_api.config import get_settings
from sme_api.db.base import Base, prepare_async_dsn

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Normalise the DSN for asyncpg (strips sslmode/channel_binding, enables TLS for
# managed hosts like Neon). connect_args are passed when the engine is built.
_DSN, _CONNECT_ARGS = prepare_async_dsn(get_settings().database_url)
config.set_main_option("sqlalchemy.url", _DSN)
target_metadata = Base.metadata


def do_run_migrations(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=NullPool,
        connect_args=_CONNECT_ARGS,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    raise SystemExit("Offline migrations are not supported for this project.")
else:
    run_migrations_online()
