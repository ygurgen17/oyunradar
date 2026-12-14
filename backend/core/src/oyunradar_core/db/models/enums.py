"""Veritabanında VARCHAR + CHECK olarak saklanan sabit değer kümeleri.

Native PostgreSQL ENUM yerine CHECK kısıtı kullanılır: yeni değer eklemek
tek bir migrasyonla, kilitlenmeden yapılabilir.
"""

from __future__ import annotations

from enum import Enum as PyEnum
from enum import StrEnum

from sqlalchemy import Enum as SAEnum


def str_enum(enum_cls: type[PyEnum], name: str) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda members: [member.value for member in members],
        validate_strings=True,
    )


class ProductType(StrEnum):
    GAME = "game"
    DLC = "dlc"
    BUNDLE = "bundle"
    EDITION = "edition"
    SOFTWARE = "software"


class MatchStatus(StrEnum):
    UNMATCHED = "unmatched"
    AUTO = "auto"
    MANUAL = "manual"
    REJECTED = "rejected"


class TrackingTier(StrEnum):
    HOT = "hot"
    LONG_TAIL = "long_tail"


class OfferStatus(StrEnum):
    ACTIVE = "active"
    STALE = "stale"
    UNAVAILABLE = "unavailable"


class PromoType(StrEnum):
    FREE_TO_KEEP = "free_to_keep"
    FREE_WEEKEND = "free_weekend"


class MatchDecision(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class DevicePlatform(StrEnum):
    ANDROID = "android"
    IOS = "ios"


class NotificationType(StrEnum):
    PRICE_ALERT = "price_alert"
    FAVORITE_PRICE_DROP = "favorite_price_drop"
    FREE_GAME = "free_game"


class RunStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    PARTIAL = "partial"
    FAILED = "failed"
