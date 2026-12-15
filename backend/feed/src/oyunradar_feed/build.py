"""Kaynak sonuçlarından mobil uygulamanın okuduğu feed JSON'unu üretir.

Feed şeması (``schema_version`` 1) — tüm tutarlar ondalık metin olarak yazılır:

- ``generated_at``: feed'in üretildiği an (UTC, ISO 8601)
- ``fx``: kullanılan kur veya ``null`` (kur alınamadıysa USD fiyatların TL karşılığı verilmez)
- ``sources``: mağaza başına ``status`` (ok / stale / failed), ``fetched_at``, ``error``
- ``free_games``: ücretsiz kampanyalar
- ``deals``: indirimler; ``price_try``/``base_price_try`` TRY fiyatlarda birebir, diğerlerinde
  kurla çevrilmiştir (``price_try_is_converted``)
- ``ratings``: ``"<mağaza>:<id>"`` → kullanıcı puanı; ``reviews``: aynı anahtar → yorumlar

Bir kaynak başarısız olursa önceki feed'deki verisi en fazla 7 gün boyunca, kendi
``fetched_at`` zamanıyla ve ``stale`` durumunda taşınır. Bayat veri asla yeni
zaman damgasıyla yazılmaz.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from oyunradar_core.domain.money import quantize
from oyunradar_feed.models import (
    Deal,
    FreeGame,
    FreeStatus,
    FxRate,
    Rating,
    Review,
    SourceResult,
    StoreCode,
)

# Alan eklemek sürümü değiştirmez (eski uygulamalar yeni alanları yok sayar).
SCHEMA_VERSION = 1
REGION = "TR"
CARRY_OVER_LIMIT = timedelta(days=7)


@dataclass(frozen=True, slots=True)
class SourceOutcome:
    store: StoreCode
    fetched_at: datetime
    result: SourceResult | None
    error: str | None = None


def _iso(value: datetime | None) -> str | None:
    return value.isoformat().replace("+00:00", "Z") if value else None


def _parse_iso(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def deal_to_dict(deal: Deal, fx: FxRate | None) -> dict[str, Any]:
    price_try: str | None = None
    base_price_try: str | None = None
    converted = False
    if deal.currency == "TRY":
        price_try, base_price_try = str(deal.final_price), str(deal.base_price)
    elif fx is not None and deal.currency == fx.currency:
        price_try = str(quantize(deal.final_price * fx.try_rate))
        base_price_try = str(quantize(deal.base_price * fx.try_rate))
        converted = True
    return {
        "id": deal.key,
        "store": deal.store.value,
        "title": deal.title,
        "url": deal.url,
        "image": deal.image,
        "currency": deal.currency,
        "base_price": str(deal.base_price),
        "final_price": str(deal.final_price),
        "discount_percent": deal.discount_percent,
        "bucket": deal.bucket,
        "price_try": price_try,
        "base_price_try": base_price_try,
        "price_try_is_converted": converted,
        "ends_at": _iso(deal.ends_at),
    }


def free_game_to_dict(game: FreeGame) -> dict[str, Any]:
    return {
        "id": game.key,
        "store": game.store.value,
        "title": game.title,
        "url": game.url,
        "image": game.image,
        "status": game.status.value,
        "starts_at": _iso(game.starts_at),
        "ends_at": _iso(game.ends_at),
    }


def rating_to_dict(rating: Rating) -> dict[str, Any]:
    return {
        "source": rating.source.value if rating.source else None,
        "score_percent": rating.score_percent,
        "review_count": rating.review_count,
    }


def review_to_dict(review: Review) -> dict[str, Any]:
    return {
        "title": review.title,
        "text": review.text,
        "stars": review.stars,
        "language": review.language,
        "posted_at": _iso(review.posted_at),
        "helpful_votes": review.helpful_votes,
    }


def _previous_items(
    previous: Mapping[str, Any] | None, store: StoreCode, key: str
) -> list[dict[str, Any]]:
    if not previous:
        return []
    items = previous.get(key)
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict) and item.get("store") == store.value]


def _previous_source(previous: Mapping[str, Any] | None, store: StoreCode) -> dict[str, Any] | None:
    if not previous or not isinstance(previous.get("sources"), list):
        return None
    for source in previous["sources"]:
        if isinstance(source, dict) and source.get("store") == store.value:
            return source
    return None


def build_feed(
    outcomes: Sequence[SourceOutcome],
    fx: FxRate | None,
    now: datetime,
    previous: Mapping[str, Any] | None = None,
    reviews: Mapping[str, list[Review]] | None = None,
    extra_ratings: Mapping[str, Rating] | None = None,
) -> dict[str, Any]:
    sources: list[dict[str, Any]] = []
    ratings: dict[str, Rating] = dict(extra_ratings or {})
    deals: list[dict[str, Any]] = []
    free_games: list[dict[str, Any]] = []

    for outcome in outcomes:
        if outcome.result is not None:
            sources.append(
                {
                    "store": outcome.store.value,
                    "status": "ok",
                    "fetched_at": _iso(outcome.fetched_at),
                    "error": None,
                    "deal_count": len(outcome.result.deals),
                    "free_count": len(outcome.result.free_games),
                }
            )
            deals.extend(deal_to_dict(d, fx) for d in outcome.result.deals)
            ratings.update(outcome.result.ratings)
            free_games.extend(free_game_to_dict(g) for g in outcome.result.free_games)
            continue

        prev_source = _previous_source(previous, outcome.store)
        prev_fetched = _parse_iso(prev_source.get("fetched_at")) if prev_source else None
        if prev_fetched is not None and now - prev_fetched <= CARRY_OVER_LIMIT:
            carried_deals = _previous_items(previous, outcome.store, "deals")
            carried_free = _previous_items(previous, outcome.store, "free_games")
            deals.extend(carried_deals)
            free_games.extend(carried_free)
            sources.append(
                {
                    "store": outcome.store.value,
                    "status": "stale",
                    "fetched_at": _iso(prev_fetched),
                    "error": outcome.error,
                    "deal_count": len(carried_deals),
                    "free_count": len(carried_free),
                }
            )
        else:
            sources.append(
                {
                    "store": outcome.store.value,
                    "status": "failed",
                    "fetched_at": None,
                    "error": outcome.error,
                    "deal_count": 0,
                    "free_count": 0,
                }
            )

    # Süresi geçmiş kampanyalar gösterilmez.
    free_games = [g for g in free_games if not _expired(g, now)]
    listed = {item["id"] for item in [*deals, *free_games]}
    free_games.sort(key=_free_sort_key)
    deals.sort(key=lambda d: (-int(d["discount_percent"]), d["title"].casefold()))

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _iso(now),
        "region": REGION,
        "fx": (
            {
                "currency": fx.currency,
                "try_rate": str(fx.try_rate),
                "rate_date": fx.rate_date,
                "source": fx.source,
            }
            if fx
            else None
        ),
        "sources": sources,
        "free_games": free_games,
        "deals": deals,
        "ratings": _merge_previous(
            {k: rating_to_dict(v) for k, v in ratings.items() if k in listed},
            previous,
            "ratings",
            listed,
        ),
        "reviews": _merge_previous(
            {
                k: [review_to_dict(r) for r in v]
                for k, v in (reviews or {}).items()
                if k in listed and v
            },
            previous,
            "reviews",
            listed,
        ),
    }


def _merge_previous(
    current: dict[str, Any], previous: Mapping[str, Any] | None, key: str, listed: set[str]
) -> dict[str, Any]:
    """Bu çalışmada alınamayan puan/yorumları, listede kalan ürünler için önceki feed'den taşır."""
    old = previous.get(key) if previous else None
    if isinstance(old, dict):
        for item_id, value in old.items():
            if item_id in listed and item_id not in current:
                current[item_id] = value
    return dict(sorted(current.items()))


def _expired(game: Mapping[str, Any], now: datetime) -> bool:
    ends_at = _parse_iso(game.get("ends_at"))
    return ends_at is not None and ends_at <= now


def _free_sort_key(game: Mapping[str, Any]) -> tuple[int, str]:
    active = game.get("status") == FreeStatus.ACTIVE.value
    anchor = game.get("ends_at") if active else game.get("starts_at")
    return (0 if active else 1, str(anchor or "9999"))


def run_source(store: StoreCode, fetch: Callable[[], SourceResult], now: datetime) -> SourceOutcome:
    try:
        return SourceOutcome(store=store, fetched_at=now, result=fetch())
    except Exception as exc:
        return SourceOutcome(
            store=store, fetched_at=now, result=None, error=f"{type(exc).__name__}: {exc}"[:500]
        )
