"""Tüm modeller; Alembic metadata'yı buradan okur."""

from oyunradar_core.db.base import Base
from oyunradar_core.db.models.catalog import Game, MatchCandidate, Store, StoreProduct
from oyunradar_core.db.models.devices import Device, Favorite, Notification, PriceAlert
from oyunradar_core.db.models.operations import CollectorRun, RawSnapshot
from oyunradar_core.db.models.pricing import (
    ExchangeRate,
    FreePromotion,
    GamePriceStats,
    PriceHistory,
    StoreOffer,
)

__all__ = [
    "Base",
    "CollectorRun",
    "Device",
    "ExchangeRate",
    "Favorite",
    "FreePromotion",
    "Game",
    "GamePriceStats",
    "MatchCandidate",
    "Notification",
    "PriceAlert",
    "PriceHistory",
    "RawSnapshot",
    "Store",
    "StoreOffer",
    "StoreProduct",
]
