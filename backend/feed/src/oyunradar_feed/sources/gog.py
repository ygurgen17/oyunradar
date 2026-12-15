"""GOG: indirimli oyunlar, Türkiye bölgesi (TRY, Haziran 2026'dan beri)."""

from __future__ import annotations

from typing import Any

import httpx

from oyunradar_feed.http import get_json
from oyunradar_feed.models import (
    Deal,
    FreeGame,
    FreeStatus,
    Rating,
    RatingSource,
    SourceResult,
    StoreCode,
)
from oyunradar_feed.sources._util import (
    ParseError,
    as_dict,
    as_list,
    decimal_or_none,
    https_url,
    non_empty_str,
)

URL = "https://catalog.gog.com/v1/catalog"
PAGE_SIZE = 48
EXPECTED_CURRENCY = "TRY"
# (sıralama, sayfa sayısı): en yüksek indirimler + şu an popüler olan indirimli oyunlar.
QUERIES: tuple[tuple[str, int], ...] = (("desc:discount", 2), ("desc:trending", 3))


def params(page: int, order: str = "desc:discount") -> dict[str, str | int]:
    return {
        "limit": PAGE_SIZE,
        "page": page,
        "order": order,
        "discounted": "eq:true",
        "productType": "in:game,pack",
        "countryCode": "TR",
        "currencyCode": EXPECTED_CURRENCY,
        "locale": "en-US",  # GOG katalog API tr-TR kabul etmiyor; fiyat/para birimi ülkeden gelir
    }


def _money(price: dict[str, Any], key: str) -> tuple[Any, str | None]:
    money = price.get(key)
    if not isinstance(money, dict):
        return None, None
    return decimal_or_none(money.get("amount")), non_empty_str(money.get("currency"))


def parse_page(payload: Any, result: SourceResult) -> int:
    """Bir sayfayı ``result``'a ekler, sayfadaki ürün sayısını döndürür."""
    root = as_dict(payload, "gog")
    products = as_list(root.get("products"), "gog.products")
    seen = {deal.external_id for deal in result.deals} | {g.external_id for g in result.free_games}

    for product in products:
        if not isinstance(product, dict):
            continue
        external_id = non_empty_str(str(product.get("id") or ""))
        title = non_empty_str(product.get("title"))
        price = product.get("price")
        if external_id is None or title is None or not isinstance(price, dict):
            continue
        if external_id in seen:
            continue
        final, final_currency = _money(price, "finalMoney")
        base, base_currency = _money(price, "baseMoney")
        if final is None or base is None:
            continue
        if final_currency != EXPECTED_CURRENCY or base_currency != EXPECTED_CURRENCY:
            got = f"{final_currency}/{base_currency}"
            raise ParseError(f"gog: beklenen para birimi {EXPECTED_CURRENCY}, gelen {got}")
        seen.add(external_id)

        slug = non_empty_str(product.get("slug"))
        url = https_url(product.get("storeLink")) or (
            f"https://www.gog.com/tr/game/{slug}" if slug else None
        )
        if url is None:
            continue
        image = https_url(product.get("coverHorizontal")) or https_url(product.get("coverVertical"))
        # GOG puanı 0–50 arası (5 yıldız × 10); yüzdeye çevrilir.
        reviews_rating = product.get("reviewsRating")
        if isinstance(reviews_rating, int) and 0 < reviews_rating <= 50:
            count = product.get("reviewsCount")
            result.ratings[f"gog:{external_id}"] = Rating(
                source=RatingSource.GOG_USERS,
                score_percent=reviews_rating * 2,
                review_count=count if isinstance(count, int) and count > 0 else None,
            )

        if final == 0 and base > 0:
            result.free_games.append(
                FreeGame(
                    store=StoreCode.GOG,
                    external_id=external_id,
                    title=title,
                    url=url,
                    image=image,
                    status=FreeStatus.ACTIVE,
                    starts_at=None,
                    ends_at=None,
                )
            )
            continue

        deal = Deal(
            store=StoreCode.GOG,
            external_id=external_id,
            title=title,
            url=url,
            image=image,
            currency=EXPECTED_CURRENCY,
            base_price=base,
            final_price=final,
        )
        if deal.discount_percent > 0:
            result.deals.append(deal)
    return len(products)


def fetch(client: httpx.Client) -> SourceResult:
    result = SourceResult(store=StoreCode.GOG)
    for order, pages in QUERIES:
        for page in range(1, pages + 1):
            if parse_page(get_json(client, URL, params(page, order)), result) < PAGE_SIZE:
                break
    return result
