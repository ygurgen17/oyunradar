"""Kaynaktan bağımsız ortak kayıt tipleri."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from oyunradar_core.domain.discount import bucket_for, compute_discount_percent


class StoreCode(StrEnum):
    STEAM = "steam"
    EPIC = "epic"
    GOG = "gog"


class FreeStatus(StrEnum):
    ACTIVE = "active"
    UPCOMING = "upcoming"


@dataclass(frozen=True, slots=True)
class Deal:
    store: StoreCode
    external_id: str
    title: str
    url: str
    image: str | None
    currency: str
    base_price: Decimal
    final_price: Decimal
    ends_at: datetime | None = None

    @property
    def key(self) -> str:
        return f"{self.store.value}:{self.external_id}"

    @property
    def discount_percent(self) -> int:
        return compute_discount_percent(self.base_price, self.final_price)

    @property
    def bucket(self) -> int | None:
        return bucket_for(self.discount_percent)


@dataclass(frozen=True, slots=True)
class FreeGame:
    store: StoreCode
    external_id: str
    title: str
    url: str
    image: str | None
    status: FreeStatus
    starts_at: datetime | None
    ends_at: datetime | None

    @property
    def key(self) -> str:
        return f"{self.store.value}:{self.external_id}"


class RatingSource(StrEnum):
    METACRITIC = "metacritic"  # eleştirmen puanı, 0–100 (Steam ürün sayfasından)
    GOG_USERS = "gog_users"  # GOG kullanıcı puanı, 5 üzerinden


@dataclass(frozen=True, slots=True)
class Rating:
    """Puan 0–100 ölçeğinde saklanır. Puan yoksa yalnızca kullanıcı sayısı olabilir."""

    source: RatingSource | None
    score_percent: int | None
    review_count: int | None


@dataclass(frozen=True, slots=True)
class Review:
    """Mağaza kullanıcı yorumu. Yazar bilgisi saklanmaz."""

    title: str | None
    text: str
    stars: int | None
    language: str
    posted_at: datetime | None
    helpful_votes: int


@dataclass(slots=True)
class SourceResult:
    """Bir mağazadan tek seferde alınan veri."""

    store: StoreCode
    deals: list[Deal] = field(default_factory=list)
    free_games: list[FreeGame] = field(default_factory=list)
    ratings: dict[str, Rating] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class FxRate:
    """1 birim ``currency`` = ``try_rate`` TL (TCMB döviz satış kuru)."""

    currency: str
    try_rate: Decimal
    rate_date: str
    source: str = "TCMB döviz satış"
