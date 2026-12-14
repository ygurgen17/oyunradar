"""Gerçek PostgreSQL üzerinde migrasyon ve şema testleri.

``OYUNRADAR_TEST_DATABASE_URL`` boş, yalnızca test için ayrılmış bir veritabanını
göstermelidir: testler ``public`` şemasını silip yeniden oluşturur.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[3]
TEST_DB_ENV = "OYUNRADAR_TEST_DATABASE_URL"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.integration)


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get(TEST_DB_ENV)
    if not url:
        pytest.skip(f"{TEST_DB_ENV} tanımlı değil; entegrasyon testleri atlandı")
    return url


def run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "OYUNRADAR_DATABASE_URL": database_url}
    return subprocess.run(  # noqa: S603 - sabit argümanlarla kendi aracımızı çalıştırıyoruz
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )


def reset_schema(database_url: str) -> None:
    import asyncio

    async def _reset() -> None:
        engine = create_async_engine(database_url)
        async with engine.begin() as conn:
            await conn.exec_driver_sql("DROP SCHEMA IF EXISTS public CASCADE")
            await conn.exec_driver_sql("CREATE SCHEMA public")
        await engine.dispose()

    asyncio.run(_reset())


@pytest.fixture(scope="session")
def alembic() -> Callable[..., subprocess.CompletedProcess[str]]:
    return run_alembic


@pytest.fixture(scope="session")
def migrated_database(database_url: str) -> Iterator[str]:
    reset_schema(database_url)
    run_alembic(database_url, "upgrade", "head")
    yield database_url


@pytest.fixture
async def engine(migrated_database: str) -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine(migrated_database)
    yield eng
    await eng.dispose()


@pytest.fixture
async def conn(engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    """Her test kendi transaction'ında çalışır ve sonunda geri alınır."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            yield connection
        finally:
            await transaction.rollback()
