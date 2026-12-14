from __future__ import annotations

import subprocess
from collections.abc import Callable

Alembic = Callable[..., subprocess.CompletedProcess[str]]


def test_downgrade_then_upgrade_round_trip(migrated_database: str, alembic: Alembic) -> None:
    alembic(migrated_database, "downgrade", "base")
    alembic(migrated_database, "upgrade", "head")


def test_models_match_migrations(migrated_database: str, alembic: Alembic) -> None:
    result = alembic(migrated_database, "check")
    assert "No new upgrade operations detected" in result.stdout + result.stderr
