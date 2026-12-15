"""GOG kullanıcı yorumları (``reviews.gog.com``). Yazar bilgisi saklanmaz."""

from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any

import httpx

from oyunradar_feed.http import get_json
from oyunradar_feed.models import Review
from oyunradar_feed.sources._util import non_empty_str, parse_iso_datetime
from oyunradar_feed.sources.text import clean_text

URL = "https://reviews.gog.com/v1/products/{product_id}/reviews"
REVIEWS_PER_GAME = 3
# Her çalışmada en fazla bu kadar ürünün yorumu alınır (listedeki ilk ürünler).
MAX_PRODUCTS = 80
REQUEST_INTERVAL_SECONDS = 0.3


def parse(payload: Any) -> list[Review]:
    embedded = payload.get("_embedded") if isinstance(payload, dict) else None
    items = embedded.get("items") if isinstance(embedded, dict) else None
    if not isinstance(items, list):
        return []
    reviews: list[Review] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        content = item.get("content")
        if not isinstance(content, dict) or not isinstance(content.get("description"), str):
            continue
        text = clean_text(content["description"])
        if len(text) < 2:
            continue
        rating = item.get("rating")
        stars = rating.get("value") if isinstance(rating, dict) else None
        votes = item.get("votes")
        upvotes = votes.get("upvotes") if isinstance(votes, dict) else None
        title = non_empty_str(content.get("title"))
        reviews.append(
            Review(
                title=clean_text(title, 120) if title else None,
                text=text,
                stars=stars if isinstance(stars, int) and 1 <= stars <= 5 else None,
                language=str(content.get("language") or ""),
                posted_at=parse_iso_datetime(item.get("date")),
                helpful_votes=upvotes if isinstance(upvotes, int) else 0,
            )
        )
    return reviews[:REVIEWS_PER_GAME]


def fetch(
    client: httpx.Client, product_ids: Iterable[str]
) -> tuple[dict[str, list[Review]], list[str]]:
    reviews: dict[str, list[Review]] = {}
    errors: list[str] = []
    for product_id in list(dict.fromkeys(product_ids))[:MAX_PRODUCTS]:
        time.sleep(REQUEST_INTERVAL_SECONDS)
        try:
            payload = get_json(
                client,
                URL.format(product_id=product_id),
                {"language": "in:tr-TR,en-US", "limit": REVIEWS_PER_GAME, "order": "desc:votes"},
            )
        except Exception as exc:
            errors.append(f"{product_id}: {exc}"[:200])
            continue
        found = parse(payload)
        if found:
            reviews[f"gog:{product_id}"] = found
    return reviews, errors
