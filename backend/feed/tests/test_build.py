from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from oyunradar_feed.build import SourceOutcome, build_feed, run_source
from oyunradar_feed.models import Deal, FreeGame, FreeStatus, FxRate, SourceResult, StoreCode

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
FX = FxRate(currency="USD", try_rate=Decimal("2"), rate_date="2026-12-15")


def deal(store: StoreCode, currency: str, base: str, final: str, title: str = "Oyun") -> Deal:
    return Deal(
        store=store,
        external_id=title,
        title=title,
        url="https://example.store/x",
        image=None,
        currency=currency,
        base_price=Decimal(base),
        final_price=Decimal(final),
    )


def free(status: FreeStatus, ends_at: datetime | None) -> FreeGame:
    return FreeGame(
        store=StoreCode.EPIC,
        external_id=f"{status}-{ends_at}",
        title="Ücretsiz",
        url="https://store.epicgames.com/tr/p/x",
        image=None,
        status=status,
        starts_at=None,
        ends_at=ends_at,
    )


def ok(
    store: StoreCode, deals: list[Deal] | None = None, frees: list[FreeGame] | None = None
) -> SourceOutcome:
    return SourceOutcome(
        store=store,
        fetched_at=NOW,
        result=SourceResult(store=store, deals=deals or [], free_games=frees or []),
    )


def test_usd_converted_with_fx_and_flagged() -> None:
    feed = build_feed(
        [ok(StoreCode.STEAM, [deal(StoreCode.STEAM, "USD", "10.00", "2.50")])], FX, NOW
    )
    item = feed["deals"][0]
    assert item["price_try"] == "5.00"
    assert item["price_try_is_converted"] is True
    assert item["discount_percent"] == 75
    assert item["bucket"] == 70


def test_try_price_not_converted() -> None:
    feed = build_feed([ok(StoreCode.GOG, [deal(StoreCode.GOG, "TRY", "100.00", "40.00")])], FX, NOW)
    assert feed["deals"][0]["price_try"] == "40.00"
    assert feed["deals"][0]["price_try_is_converted"] is False


def test_usd_without_fx_has_no_try_price() -> None:
    feed = build_feed(
        [ok(StoreCode.STEAM, [deal(StoreCode.STEAM, "USD", "10.00", "2.50")])], None, NOW
    )
    assert feed["deals"][0]["price_try"] is None
    assert feed["fx"] is None


def test_deals_sorted_by_discount_desc() -> None:
    deals = [
        deal(StoreCode.GOG, "TRY", "100", "50", "B"),
        deal(StoreCode.GOG, "TRY", "100", "10", "A"),
    ]
    feed = build_feed([ok(StoreCode.GOG, deals)], FX, NOW)
    assert [d["discount_percent"] for d in feed["deals"]] == [90, 50]


def test_expired_free_games_dropped_and_active_first() -> None:
    frees = [
        free(FreeStatus.UPCOMING, NOW + timedelta(days=14)),
        free(FreeStatus.ACTIVE, NOW - timedelta(minutes=1)),
        free(FreeStatus.ACTIVE, NOW + timedelta(days=3)),
    ]
    feed = build_feed([ok(StoreCode.EPIC, frees=frees)], FX, NOW)
    assert [g["status"] for g in feed["free_games"]] == ["active", "upcoming"]


def test_failed_source_carries_previous_data_as_stale() -> None:
    previous = build_feed(
        [ok(StoreCode.GOG, [deal(StoreCode.GOG, "TRY", "100", "40")])], FX, NOW - timedelta(hours=3)
    )
    # Önceki feed'in fetched_at değeri NOW olarak yazıldı; 3 saat öncesini simüle et.
    previous["sources"][0]["fetched_at"] = (NOW - timedelta(hours=3)).isoformat()
    failed = SourceOutcome(store=StoreCode.GOG, fetched_at=NOW, result=None, error="HTTP 503")
    feed = build_feed([failed], FX, NOW, previous)
    source = feed["sources"][0]
    assert source["status"] == "stale"
    assert source["error"] == "HTTP 503"
    assert source["fetched_at"].startswith("2026-12-15T09:00")
    assert len(feed["deals"]) == 1


def test_failed_source_without_recent_previous_is_empty() -> None:
    previous = build_feed([ok(StoreCode.GOG, [deal(StoreCode.GOG, "TRY", "100", "40")])], FX, NOW)
    previous["sources"][0]["fetched_at"] = (NOW - timedelta(days=8)).isoformat()
    failed = SourceOutcome(store=StoreCode.GOG, fetched_at=NOW, result=None, error="x")
    feed = build_feed([failed], FX, NOW, previous)
    assert feed["sources"][0]["status"] == "failed"
    assert feed["deals"] == []


def test_run_source_captures_errors() -> None:
    def boom() -> SourceResult:
        raise RuntimeError("bağlantı yok")

    outcome = run_source(StoreCode.STEAM, boom, NOW)
    assert outcome.result is None
    assert outcome.error == "RuntimeError: bağlantı yok"


def test_try_prices_and_ratings_reviews_included_for_listed_items() -> None:
    from oyunradar_feed.models import Rating, RatingSource, Review

    steam_deal = deal(StoreCode.STEAM, "USD", "10.00", "2.50", "x")
    result = SourceResult(store=StoreCode.STEAM, deals=[steam_deal])
    outcome = SourceOutcome(store=StoreCode.STEAM, fetched_at=NOW, result=result)
    review = Review("Başlık", "Harika", 5, "tr-TR", NOW, 3)
    feed = build_feed(
        [outcome],
        FX,
        NOW,
        reviews={"steam:x": [review], "steam:yok": [review]},
        extra_ratings={
            "steam:x": Rating(RatingSource.METACRITIC, 91, 1200),
            "steam:yok": Rating(None, None, 1),
        },
    )
    assert feed["deals"][0]["base_price_try"] == "20.00"
    assert feed["ratings"] == {
        "steam:x": {"source": "metacritic", "score_percent": 91, "review_count": 1200}
    }
    assert list(feed["reviews"]) == ["steam:x"]
    assert feed["reviews"]["steam:x"][0]["stars"] == 5


def test_ratings_carried_from_previous_when_missing() -> None:
    steam_deal = deal(StoreCode.STEAM, "USD", "10.00", "2.50", "x")
    outcome = SourceOutcome(
        store=StoreCode.STEAM,
        fetched_at=NOW,
        result=SourceResult(store=StoreCode.STEAM, deals=[steam_deal]),
    )
    previous = {"ratings": {"steam:x": {"source": None, "score_percent": 80, "review_count": 5}}}
    feed = build_feed([outcome], FX, NOW, previous)
    assert feed["ratings"]["steam:x"]["score_percent"] == 80
