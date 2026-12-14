"""Demo sürüm kullanıcı modeli: hesap yok, kimlik anonim cihazdır.

Uygulama ilk açılışta rastgele bir UUID üretir ve güvenli depolamada saklar.
Hesap sistemi eklendiğinde ``users`` tablosu ve ``devices.user_id`` kolonu
eklenecek; mevcut favori ve alarmlar cihaz üzerinden kullanıcıya bağlanacak.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from oyunradar_core.db.base import Base, CreatedAt, Price, Timestamp
from oyunradar_core.db.models.enums import DevicePlatform, NotificationType, str_enum


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    platform: Mapped[DevicePlatform] = mapped_column(str_enum(DevicePlatform, "device_platform"))
    fcm_token: Mapped[str | None] = mapped_column(String(512), unique=True)
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, server_default="true")
    app_version: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[CreatedAt]
    last_seen_at: Mapped[CreatedAt]


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint("device_id", "game_id"),
        Index("ix_favorites_game_id", "game_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    device_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"))
    notify_on_any_drop: Mapped[bool] = mapped_column(Boolean, server_default="false")
    created_at: Mapped[CreatedAt]


class PriceAlert(Base):
    __tablename__ = "price_alerts"
    __table_args__ = (
        CheckConstraint("target_price_try > 0", name="target_price_positive"),
        Index("ix_price_alerts_active_game", "game_id", postgresql_where="is_active"),
        Index("ix_price_alerts_device_id", "device_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    device_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"))
    target_price_try: Mapped[Price]
    # Boş/NULL = tüm mağazalar.
    store_ids: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")
    created_at: Mapped[CreatedAt]
    last_triggered_at: Mapped[Timestamp | None]
    last_triggered_price_try: Mapped[Price | None]


class Notification(Base):
    """Gönderilen bildirim günlüğü; ``dedupe_key`` aynı bildirimin iki kez gitmesini önler."""

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_device_created", "device_id", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    device_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    type: Mapped[NotificationType] = mapped_column(str_enum(NotificationType, "notification_type"))
    game_id: Mapped[int | None] = mapped_column(ForeignKey("games.id", ondelete="SET NULL"))
    dedupe_key: Mapped[str] = mapped_column(String(200), unique=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[CreatedAt]
    sent_at: Mapped[Timestamp | None]
    fcm_message_id: Mapped[str | None] = mapped_column(String(200))
    error: Mapped[str | None] = mapped_column(Text)
