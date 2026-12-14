"""Steam: öne çıkan listeler (``featuredcategories``), Türkiye bölgesi.

Yanıttaki tüm listeler (indirimler, çok satanlar, yeni çıkanlar…) taranır;
yalnızca indirimde olan veya geçici olarak ücretsiz olan ürünler alınır.

Steam Türkiye fiyatlarını Kasım 2023'ten beri USD olarak verir (MENA-USD bölgesi).
Tutarlar cent cinsinden tam sayıdır.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import httpx

from oyunradar_feed.http import get_json
from oyunradar_feed.models import Deal, FreeGame, FreeStatus, SourceResult, StoreCode
from oyunradar_feed.sources._util import as_dict, as_list, https_url, non_empty_str

URL = "https://store.steampowered.com/api/featuredcategories"
PARAMS = {"cc": "tr", "l": "turkish"}
ALLOWED_CURRENCIES = frozenset({"USD", "TRY"})


def _cents(value: Any) -> Decimal | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return Decimal(value).scaleb(-2)
    return None


def parse(payload: Any) -> SourceResult:
    root = as_dict(payload, "steam")
    # "specials" her zaman bulunmalı; yoksa yanıt yapısı değişmiştir.
    as_list(as_dict(root.get("specials"), "steam.specials").get("items"), "steam.items")
    items: list[Any] = []
    for section in root.values():
        if isinstance(section, dict) and isinstance(section.get("items"), list):
            items.extend(section["items"])
    result = SourceResult(store=StoreCode.STEAM)
    seen: set[str] = set()

    for raw in items:
        if not isinstance(raw, dict):
            continue
        app_id = raw.get("id")
        title = non_empty_str(raw.get("name"))
        currency = non_empty_str(raw.get("currency"))
        final = _cents(raw.get("final_price"))
        if not isinstance(app_id, int) or title is None or final is None:
            continue
        if currency not in ALLOWED_CURRENCIES:
            continue
        external_id = str(app_id)
        if external_id in seen:
            continue
        seen.add(external_id)

        base = _cents(raw.get("original_price")) or final
        expiration = raw.get("discount_expiration")
        ends_at = (
            datetime.fromtimestamp(expiration, tz=UTC)
            if isinstance(expiration, int) and expiration > 0
            else None
        )
        url = f"https://store.steampowered.com/app/{external_id}/"
        image = https_url(raw.get("header_image")) or https_url(raw.get("large_capsule_image"))

        if final == 0 and base > 0:
            result.free_games.append(
                FreeGame(
                    store=StoreCode.STEAM,
                    external_id=external_id,
                    title=title,
                    url=url,
                    image=image,
                    status=FreeStatus.ACTIVE,
                    starts_at=None,
                    ends_at=ends_at,
                )
            )
            continue

        deal = Deal(
            store=StoreCode.STEAM,
            external_id=external_id,
            title=title,
            url=url,
            image=image,
            currency=currency,
            base_price=base,
            final_price=final,
            ends_at=ends_at,
        )
        if deal.discount_percent > 0:
            result.deals.append(deal)

    return result


def fetch(client: httpx.Client) -> SourceResult:
    return parse(get_json(client, URL, PARAMS))
