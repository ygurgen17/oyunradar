"""Parser testleri.

Buradaki girdiler mağaza yanıtlarının YAPISINI temsil eden asgari test girdileridir;
uygulamada gösterilen veri değildir. Gerçek yanıtlarla doğrulama CI'daki feed
çalışmasında ham yanıtlar kaydedilerek yapılır.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from oyunradar_feed.models import FreeStatus
from oyunradar_feed.sources import epic, gog, steam, tcmb
from oyunradar_feed.sources._util import ParseError


def steam_item(**overrides: object) -> dict[str, object]:
    item: dict[str, object] = {
        "id": 10,
        "name": "Test Oyunu",
        "currency": "USD",
        "original_price": 1999,
        "final_price": 499,
        "discount_expiration": 1798000000,
        "header_image": "https://cdn.example/header.jpg",
    }
    item.update(overrides)
    return item


class TestSteam:
    def test_parses_discounted_item_in_usd(self) -> None:
        result = steam.parse({"specials": {"items": [steam_item()]}})
        deal = result.deals[0]
        assert (deal.base_price, deal.final_price, deal.currency) == (
            Decimal("19.99"),
            Decimal("4.99"),
            "USD",
        )
        assert deal.discount_percent == 75
        assert deal.url == "https://store.steampowered.com/app/10/"
        assert deal.ends_at == datetime.fromtimestamp(1798000000, tz=UTC)

    def test_free_item_becomes_free_game(self) -> None:
        result = steam.parse({"specials": {"items": [steam_item(final_price=0)]}})
        assert result.deals == []
        assert result.free_games[0].status is FreeStatus.ACTIVE

    @pytest.mark.parametrize(
        "item",
        [
            steam_item(currency="EUR"),
            steam_item(final_price=4.99),
            steam_item(name=""),
            steam_item(original_price=499),  # indirim yok
        ],
    )
    def test_invalid_or_non_deal_items_skipped(self, item: dict[str, object]) -> None:
        assert steam.parse({"specials": {"items": [item]}}).deals == []

    def test_items_from_all_sections_are_scanned(self) -> None:
        payload = {
            "specials": {"items": [steam_item()]},
            "top_sellers": {"items": [steam_item(id=11), steam_item(id=12, original_price=499)]},
            "status": 1,
        }
        assert [d.external_id for d in steam.parse(payload).deals] == ["10", "11"]

    def test_duplicates_removed(self) -> None:
        result = steam.parse({"specials": {"items": [steam_item(), steam_item()]}})
        assert len(result.deals) == 1

    def test_unexpected_structure_raises(self) -> None:
        with pytest.raises(ParseError):
            steam.parse({"specials": None})


def epic_element(promotions: object, **overrides: object) -> dict[str, object]:
    element: dict[str, object] = {
        "id": "abc",
        "title": "Ücretsiz Oyun",
        "offerMappings": [{"pageSlug": "ucretsiz-oyun", "pageType": "productHome"}],
        "keyImages": [{"type": "OfferImageWide", "url": "https://cdn.example/wide.jpg"}],
        "promotions": promotions,
    }
    element.update(overrides)
    return element


def epic_payload(*elements: object) -> dict[str, object]:
    return {"data": {"Catalog": {"searchStore": {"elements": list(elements)}}}}


def promo(percentage: int) -> list[dict[str, object]]:
    return [
        {
            "promotionalOffers": [
                {
                    "startDate": "2026-12-11T16:00:00.000Z",
                    "endDate": "2026-12-18T16:00:00.000Z",
                    "discountSetting": {
                        "discountType": "PERCENTAGE",
                        "discountPercentage": percentage,
                    },
                }
            ]
        }
    ]


class TestEpic:
    def test_active_free_game(self) -> None:
        result = epic.parse(
            epic_payload(
                epic_element({"promotionalOffers": promo(0), "upcomingPromotionalOffers": []})
            )
        )
        game = result.free_games[0]
        assert game.status is FreeStatus.ACTIVE
        assert game.url == "https://store.epicgames.com/tr/p/ucretsiz-oyun"
        assert game.ends_at == datetime(2026, 12, 18, 16, tzinfo=UTC)
        assert game.image == "https://cdn.example/wide.jpg"

    def test_upcoming_free_game(self) -> None:
        result = epic.parse(
            epic_payload(
                epic_element({"promotionalOffers": [], "upcomingPromotionalOffers": promo(0)})
            )
        )
        assert result.free_games[0].status is FreeStatus.UPCOMING

    def test_partial_discount_is_not_free(self) -> None:
        result = epic.parse(
            epic_payload(
                epic_element({"promotionalOffers": promo(50), "upcomingPromotionalOffers": []})
            )
        )
        assert result.free_games == []

    def test_missing_slug_links_to_free_games_page(self) -> None:
        element = epic_element(
            {"promotionalOffers": promo(0)}, offerMappings=[], catalogNs={"mappings": []}
        )
        assert epic.parse(epic_payload(element)).free_games[0].url == epic.FREE_GAMES_PAGE

    def test_invalid_slug_links_to_free_games_page(self) -> None:
        element = epic_element(
            {"promotionalOffers": promo(0)}, offerMappings=[{"pageSlug": "[]"}], productSlug="[]"
        )
        assert epic.parse(epic_payload(element)).free_games[0].url == epic.FREE_GAMES_PAGE

    def test_element_without_promotions_skipped(self) -> None:
        assert epic.parse(epic_payload(epic_element(None))).free_games == []


def gog_product(final: str, base: str, currency: str = "TRY") -> dict[str, object]:
    return {
        "id": "123",
        "title": "GOG Oyunu",
        "slug": "gog_oyunu",
        "storeLink": "https://www.gog.com/tr/game/gog_oyunu",
        "coverHorizontal": "https://images.gog.com/x.jpg",
        "price": {
            "finalMoney": {"amount": final, "currency": currency},
            "baseMoney": {"amount": base, "currency": currency},
        },
    }


class TestGog:
    def test_parses_try_deal(self) -> None:
        result = gog.SourceResult(store=gog.StoreCode.GOG)
        count = gog.parse_page({"products": [gog_product("49.90", "249.50")]}, result)
        assert count == 1
        assert result.deals[0].discount_percent == 80
        assert result.deals[0].currency == "TRY"

    def test_zero_price_is_free(self) -> None:
        result = gog.SourceResult(store=gog.StoreCode.GOG)
        gog.parse_page({"products": [gog_product("0.00", "99.00")]}, result)
        assert result.free_games and not result.deals

    def test_unexpected_currency_fails_loudly(self) -> None:
        result = gog.SourceResult(store=gog.StoreCode.GOG)
        with pytest.raises(ParseError):
            gog.parse_page({"products": [gog_product("1.00", "2.00", "USD")]}, result)


TCMB_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Tarih_Date Tarih="15.12.2026" Date="12/15/2026" Bulten_No="2026/240">
 <Currency CrossOrder="0" Kod="USD" CurrencyCode="USD">
  <Unit>1</Unit><ForexBuying>1.0000</ForexBuying><ForexSelling>1.2345</ForexSelling>
 </Currency>
 <Currency CrossOrder="1" Kod="JPY" CurrencyCode="JPY">
  <Unit>100</Unit><ForexBuying>1.0000</ForexBuying><ForexSelling>2.0000</ForexSelling>
 </Currency>
</Tarih_Date>"""


class TestTcmb:
    def test_parses_usd_selling_rate(self) -> None:
        rate = tcmb.parse(TCMB_XML)
        assert rate.try_rate == Decimal("1.2345")
        assert rate.rate_date == "2026-12-15"

    def test_unit_is_respected(self) -> None:
        assert tcmb.parse(TCMB_XML, "JPY").try_rate == Decimal("0.02")

    def test_missing_currency_raises(self) -> None:
        with pytest.raises(ParseError):
            tcmb.parse(TCMB_XML, "EUR")

    def test_entity_declarations_rejected(self) -> None:
        with pytest.raises(ParseError):
            tcmb.parse('<!DOCTYPE x [<!ENTITY a "b">]><x/>')


class TestSteamRatings:
    def test_metacritic_and_recommendations(self) -> None:
        from oyunradar_feed.sources import steam_ratings

        payload = {
            "292030": {
                "success": True,
                "data": {"metacritic": {"score": 93}, "recommendations": {"total": 869308}},
            }
        }
        rating = steam_ratings.parse(payload, "292030")
        assert rating is not None
        assert (rating.source, rating.score_percent, rating.review_count) == (
            "metacritic",
            93,
            869308,
        )

    def test_recommendations_only(self) -> None:
        from oyunradar_feed.sources import steam_ratings

        payload = {"1": {"success": True, "data": {"recommendations": {"total": 50}}}}
        rating = steam_ratings.parse(payload, "1")
        assert rating is not None
        assert (rating.source, rating.score_percent, rating.review_count) == (None, None, 50)

    def test_missing_data(self) -> None:
        from oyunradar_feed.sources import steam_ratings

        assert steam_ratings.parse({"1": {"success": False}}, "1") is None
        assert steam_ratings.parse({"1": {"success": True, "data": []}}, "1") is None


class TestGogReviews:
    def test_reviews_are_cleaned_and_anonymous(self) -> None:
        from oyunradar_feed.sources import gog_reviews

        payload = {
            "_embedded": {
                "items": [
                    {
                        "content": {
                            "title": "Klasik",
                            "description": "Çok   iyi &amp; <b>güzel</b>",
                            "language": "tr-TR",
                        },
                        "reviewer": {"username": "biri"},
                        "votes": {"upvotes": 7},
                        "date": "2011-04-14T14:19:46+03:00",
                        "rating": {"value": 5},
                    },
                    {"content": {"description": " "}},
                ]
            }
        }
        reviews = gog_reviews.parse(payload)
        assert len(reviews) == 1
        review = reviews[0]
        assert (review.title, review.text, review.stars, review.helpful_votes) == (
            "Klasik",
            "Çok iyi & güzel",
            5,
            7,
        )
        assert not hasattr(review, "reviewer")

    def test_unexpected_shape(self) -> None:
        from oyunradar_feed.sources import gog_reviews

        assert gog_reviews.parse({"_embedded": None}) == []

    def test_long_text_truncated(self) -> None:
        from oyunradar_feed.sources.text import MAX_TEXT_LENGTH, clean_text

        assert len(clean_text("a" * 900)) == MAX_TEXT_LENGTH


class TestGogRating:
    def test_reviews_rating_converted_to_percent(self) -> None:
        product = gog_product("10.00", "100.00") | {"reviewsRating": 43}
        result = gog.SourceResult(store=gog.StoreCode.GOG)
        gog.parse_page({"products": [product]}, result)
        assert result.ratings["gog:123"].score_percent == 86
        assert result.ratings["gog:123"].source == "gog_users"
