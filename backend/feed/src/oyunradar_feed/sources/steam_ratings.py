"""Steam ürün puanı: Metacritic eleştirmen puanı ve kullanıcı öneri sayısı (``appdetails``).

Steam'in kullanıcı yorumu servisi (``appreviews``) GitHub Actions sunucularından
gelen istekleri ana sayfaya yönlendirdiği için kullanılamıyor.
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any

import httpx

from oyunradar_feed.http import get_json
from oyunradar_feed.models import Rating, RatingSource

URL = "https://store.steampowered.com/api/appdetails"
# Mağaza ucu IP başına ~200 istek / 5 dk ile sınırlı.
REQUEST_INTERVAL_SECONDS = 1.6


def parse(payload: Any, app_id: str) -> Rating | None:
    entry = payload.get(app_id) if isinstance(payload, dict) else None
    data = entry.get("data") if isinstance(entry, dict) and entry.get("success") else None
    if not isinstance(data, dict):
        return None
    metacritic = data.get("metacritic")
    score = metacritic.get("score") if isinstance(metacritic, dict) else None
    recommendations = data.get("recommendations")
    total = recommendations.get("total") if isinstance(recommendations, dict) else None
    valid_score = score if isinstance(score, int) and 0 < score <= 100 else None
    valid_total = total if isinstance(total, int) and total > 0 else None
    if valid_score is None and valid_total is None:
        return None
    return Rating(
        source=RatingSource.METACRITIC if valid_score is not None else None,
        score_percent=valid_score,
        review_count=valid_total,
    )


def fetch(client: httpx.Client, app_ids: Iterable[str]) -> tuple[dict[str, Rating], list[str]]:
    ratings: dict[str, Rating] = {}
    errors: list[str] = []
    for app_id in dict.fromkeys(app_ids):
        time.sleep(REQUEST_INTERVAL_SECONDS)
        try:
            payload = get_json(
                client, URL, {"appids": app_id, "cc": "tr", "filters": "metacritic,recommendations"}
            )
        except Exception as exc:
            errors.append(f"{app_id}: {exc}"[:200])
            continue
        rating = parse(payload, app_id)
        if rating is not None:
            ratings[f"steam:{app_id}"] = rating
    return ratings, errors
