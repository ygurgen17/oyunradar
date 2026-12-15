"""Steam kullanıcı puanları ve yorumları (``appreviews``).

Her uygulama için genel puan (tüm diller) ve en faydalı Türkçe yorumlar alınır;
Türkçe yorum yoksa İngilizce yorumlar kullanılır. Yazar adı ve hesap bilgisi
saklanmaz.
"""

from __future__ import annotations

import re
import time
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

import httpx

from oyunradar_feed.http import get_json
from oyunradar_feed.models import Rating, Review
from oyunradar_feed.sources._util import as_dict

URL = "https://store.steampowered.com/appreviews/{app_id}"
REVIEWS_PER_GAME = 3
MAX_TEXT_LENGTH = 500
REQUEST_INTERVAL_SECONDS = 0.4

_BBCODE = re.compile(r"\[/?[a-zA-Z0-9*]+(?:=[^\]]*)?\]")
_WHITESPACE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    cleaned = _WHITESPACE.sub(" ", _BBCODE.sub(" ", text)).strip()
    if len(cleaned) > MAX_TEXT_LENGTH:
        cleaned = cleaned[: MAX_TEXT_LENGTH - 1].rstrip() + "…"
    return cleaned


def parse_summary(payload: Any) -> Rating | None:
    root = as_dict(payload, "steam_reviews")
    summary = root.get("query_summary")
    if root.get("success") != 1 or not isinstance(summary, dict):
        return None
    positive = summary.get("total_positive")
    total = summary.get("total_reviews")
    if not isinstance(positive, int) or not isinstance(total, int) or total <= 0:
        return None
    label = summary.get("review_score_desc")
    return Rating(
        score_percent=round(positive * 100 / total),
        review_count=total,
        label=label if isinstance(label, str) and label else None,
    )


def parse_reviews(payload: Any) -> list[Review]:
    root = as_dict(payload, "steam_reviews")
    raw_reviews = root.get("reviews")
    if root.get("success") != 1 or not isinstance(raw_reviews, list):
        return []
    reviews: list[Review] = []
    for raw in raw_reviews:
        if not isinstance(raw, dict) or not isinstance(raw.get("review"), str):
            continue
        text = clean_text(raw["review"])
        if len(text) < 2:
            continue
        created = raw.get("timestamp_created")
        author = raw.get("author")
        minutes = (
            (author.get("playtime_at_review") or author.get("playtime_forever"))
            if isinstance(author, dict)
            else None
        )
        votes = raw.get("votes_up")
        reviews.append(
            Review(
                recommended=raw.get("voted_up") is True,
                text=text,
                language=str(raw.get("language") or ""),
                posted_at=(
                    datetime.fromtimestamp(created, tz=UTC) if isinstance(created, int) else None
                ),
                playtime_hours=minutes // 60 if isinstance(minutes, int) else None,
                helpful_votes=votes if isinstance(votes, int) else 0,
            )
        )
    return reviews[:REVIEWS_PER_GAME]


def _query(client: httpx.Client, app_id: str, language: str, count: int) -> Any:
    time.sleep(REQUEST_INTERVAL_SECONDS)
    return get_json(
        client,
        URL.format(app_id=app_id),
        {
            "json": 1,
            "language": language,
            "num_per_page": count,
            "filter": "all",
            "purchase_type": "all",
            "review_type": "all",
        },
    )


def fetch(
    client: httpx.Client, app_ids: Iterable[str]
) -> tuple[dict[str, Rating], dict[str, list[Review]], list[str]]:
    """Puanları, yorumları ve alınamayan uygulamaların hatalarını döndürür."""
    ratings: dict[str, Rating] = {}
    reviews: dict[str, list[Review]] = {}
    errors: list[str] = []
    for app_id in dict.fromkeys(app_ids):
        key = f"steam:{app_id}"
        try:
            rating = parse_summary(_query(client, app_id, "all", 0))
            if rating is not None:
                ratings[key] = rating
            found = parse_reviews(_query(client, app_id, "turkish", REVIEWS_PER_GAME))
            if not found:
                found = parse_reviews(_query(client, app_id, "english", REVIEWS_PER_GAME))
            if found:
                reviews[key] = found
        except Exception as exc:
            errors.append(f"{app_id}: {exc}"[:200])
    return ratings, reviews, errors
