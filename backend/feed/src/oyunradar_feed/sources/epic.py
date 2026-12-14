"""Epic Games Store: ücretsiz oyun kampanyaları, Türkiye bölgesi.

Herkese açık ``freeGamesPromotions`` ucu kullanılır. Epic fiyat verisi için yasal
bir kaynak bulunmadığından demo yalnızca ücretsiz kampanyaları gösterir.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import httpx

from oyunradar_feed.http import get_json
from oyunradar_feed.models import FreeGame, FreeStatus, SourceResult, StoreCode
from oyunradar_feed.sources._util import (
    as_dict,
    as_list,
    https_url,
    non_empty_str,
    parse_iso_datetime,
)

URL = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
PARAMS = {"locale": "tr", "country": "TR", "allowCountries": "TR"}
STORE_BASE = "https://store.epicgames.com/tr"
FREE_GAMES_PAGE = f"{STORE_BASE}/free-games"
# Gizli ("Mystery") oyunlarda pageSlug "[]" gibi geçersiz değerler gelebiliyor.
_VALID_SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]*(?:/[a-z0-9][a-z0-9._-]*)*$")
IMAGE_PREFERENCE = ("OfferImageWide", "DieselStoreFrontWide", "Thumbnail", "OfferImageTall")


def _slug(element: dict[str, Any]) -> str | None:
    for key in ("offerMappings", "catalogNs"):
        container = element.get(key)
        mappings = container.get("mappings") if isinstance(container, dict) else container
        if isinstance(mappings, list):
            for mapping in mappings:
                if isinstance(mapping, dict):
                    slug = non_empty_str(mapping.get("pageSlug"))
                    if slug and _VALID_SLUG.match(slug):
                        return slug
    slug = non_empty_str(element.get("productSlug"))
    if slug:
        slug = slug.removesuffix("/home")
        if _VALID_SLUG.match(slug):
            return slug
    return None


def _image(element: dict[str, Any]) -> str | None:
    images = element.get("keyImages")
    if not isinstance(images, list):
        return None
    by_type = {
        img.get("type"): https_url(img.get("url")) for img in images if isinstance(img, dict)
    }
    for kind in IMAGE_PREFERENCE:
        if by_type.get(kind):
            return by_type[kind]
    return None


def _free_window(groups: Any) -> tuple[datetime | None, datetime | None] | None:
    """%100 indirimli (ücretsiz) kampanya penceresini döndürür; yoksa None."""
    if not isinstance(groups, list):
        return None
    for group in groups:
        offers = group.get("promotionalOffers") if isinstance(group, dict) else None
        if not isinstance(offers, list):
            continue
        for offer in offers:
            if not isinstance(offer, dict):
                continue
            setting = offer.get("discountSetting")
            percentage = setting.get("discountPercentage") if isinstance(setting, dict) else None
            # Epic'te discountPercentage "ödenecek oran"dır: 0 = tamamen ücretsiz.
            if percentage == 0:
                return parse_iso_datetime(offer.get("startDate")), parse_iso_datetime(
                    offer.get("endDate")
                )
    return None


def parse(payload: Any) -> SourceResult:
    root = as_dict(payload, "epic")
    data = as_dict(root.get("data"), "epic.data")
    catalog = as_dict(data.get("Catalog"), "epic.Catalog")
    store = as_dict(catalog.get("searchStore"), "epic.searchStore")
    elements = as_list(store.get("elements"), "epic.elements")

    result = SourceResult(store=StoreCode.EPIC)
    for element in elements:
        if not isinstance(element, dict):
            continue
        title = non_empty_str(element.get("title"))
        external_id = non_empty_str(element.get("id"))
        promotions = element.get("promotions")
        if title is None or external_id is None or not isinstance(promotions, dict):
            continue

        status: FreeStatus | None = None
        window = _free_window(promotions.get("promotionalOffers"))
        if window is not None:
            status = FreeStatus.ACTIVE
        else:
            window = _free_window(promotions.get("upcomingPromotionalOffers"))
            if window is not None:
                status = FreeStatus.UPCOMING
        if status is None or window is None:
            continue

        slug = _slug(element)
        result.free_games.append(
            FreeGame(
                store=StoreCode.EPIC,
                external_id=external_id,
                title=title,
                url=f"{STORE_BASE}/p/{slug}" if slug else FREE_GAMES_PAGE,
                image=_image(element),
                status=status,
                starts_at=window[0],
                ends_at=window[1],
            )
        )
    return result


def fetch(client: httpx.Client) -> SourceResult:
    return parse(get_json(client, URL, PARAMS))
