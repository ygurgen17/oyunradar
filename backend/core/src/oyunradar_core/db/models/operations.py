"""Operasyon kayıtları: collector çalışmaları ve ham yanıt arşivi."""

from __future__ import annotations

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from oyunradar_core.db.base import Base, CreatedAt, Timestamp
from oyunradar_core.db.models.enums import RunStatus, str_enum


class CollectorRun(Base):
    __tablename__ = "collector_runs"
    __table_args__ = (
        CheckConstraint("items_seen >= 0 AND items_changed >= 0", name="counts_non_negative"),
        CheckConstraint(
            "finished_at IS NULL OR finished_at >= started_at", name="finished_after_start"
        ),
        Index("ix_collector_runs_store_job_started", "store_id", "job", "started_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # Kur çekimi gibi mağazaya bağlı olmayan işler için NULL.
    store_id: Mapped[int | None] = mapped_column(ForeignKey("stores.id", ondelete="RESTRICT"))
    job: Mapped[str] = mapped_column(String(64))
    status: Mapped[RunStatus] = mapped_column(
        str_enum(RunStatus, "run_status"), server_default=RunStatus.RUNNING.value
    )
    started_at: Mapped[CreatedAt]
    finished_at: Mapped[Timestamp | None]
    items_seen: Mapped[int] = mapped_column(Integer, server_default="0")
    items_changed: Mapped[int] = mapped_column(Integer, server_default="0")
    error: Mapped[str | None] = mapped_column(Text)


class RawSnapshot(Base):
    """Mağazadan gelen ham yanıtın nesne depolamadaki yeri (hata ayıklama, yeniden işleme)."""

    __tablename__ = "raw_snapshots"
    __table_args__ = (
        CheckConstraint("byte_size >= 0", name="byte_size_non_negative"),
        Index("ix_raw_snapshots_run_id", "collector_run_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    collector_run_id: Mapped[int] = mapped_column(
        ForeignKey("collector_runs.id", ondelete="CASCADE")
    )
    store_id: Mapped[int | None] = mapped_column(ForeignKey("stores.id", ondelete="RESTRICT"))
    object_key: Mapped[str] = mapped_column(String(500), unique=True)
    sha256: Mapped[str] = mapped_column(CHAR(64))
    byte_size: Mapped[int] = mapped_column(BigInteger)
    fetched_at: Mapped[CreatedAt]
