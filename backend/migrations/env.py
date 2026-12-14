"""Alembic ortamı (async, asyncpg)."""

from __future__ import annotations

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Index
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.sql.schema import SchemaItem

from oyunradar_core.db.models import Base
from oyunradar_core.db.partitions import PARENT_TABLE

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def include_object(
    obj: SchemaItem,
    name: str | None,
    type_: str,
    reflected: bool,
    compare_to: SchemaItem | None,
) -> bool:
    """price_history'nin aylık bölümleri modelde yoktur; autogenerate onları yok saymalı."""
    if type_ == "table" and reflected and name and name.startswith(f"{PARENT_TABLE}_"):
        return False
    if type_ == "index" and reflected and isinstance(obj, Index):
        table_name = obj.table.name if obj.table is not None else ""
        if table_name.startswith(f"{PARENT_TABLE}_"):
            return False
    return True


def _database_url() -> str:
    url = config.attributes.get("database_url") or os.environ.get("OYUNRADAR_DATABASE_URL")
    if not url:
        raise RuntimeError("OYUNRADAR_DATABASE_URL tanımlı değil")
    return str(url)


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def _run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


async def _run_async() -> None:
    engine = create_async_engine(_database_url())
    async with engine.connect() as connection:
        await connection.run_sync(_run)
    await engine.dispose()


def run_migrations_online() -> None:
    connection = config.attributes.get("connection")
    if connection is not None:
        _run(connection)
        return
    asyncio.run(_run_async())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
