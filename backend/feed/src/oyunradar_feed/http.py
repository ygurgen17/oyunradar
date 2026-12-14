"""Kendini tanıtan, sınırlı yeniden deneme yapan HTTP istemcisi."""

from __future__ import annotations

import time
from typing import Any

import httpx

from oyunradar_feed import __version__

USER_AGENT = f"OyunRadarBot/{__version__} (+https://github.com/ygurgen17/oyunradar)"
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
MAX_ATTEMPTS = 3
MAX_RETRY_AFTER_SECONDS = 30.0


class FetchError(RuntimeError):
    """Kaynaktan veri alınamadı."""


def create_client() -> httpx.Client:
    return httpx.Client(
        timeout=httpx.Timeout(20.0),
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/xml;q=0.9"},
        follow_redirects=True,
    )


def _retry_delay(response: httpx.Response | None, attempt: int) -> float:
    if response is not None:
        header = response.headers.get("Retry-After")
        if header and header.isdigit():
            return min(float(header), MAX_RETRY_AFTER_SECONDS)
    return float(2**attempt)


def get(client: httpx.Client, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
    """GET isteği; 429/5xx ve ağ hatalarında en fazla 3 deneme yapar."""
    last_error = ""
    for attempt in range(MAX_ATTEMPTS):
        response: httpx.Response | None = None
        try:
            response = client.get(url, params=params)
        except httpx.TransportError as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        else:
            if response.status_code == 200:
                return response
            last_error = f"HTTP {response.status_code}"
            if response.status_code not in RETRY_STATUSES:
                break
        if attempt < MAX_ATTEMPTS - 1:
            time.sleep(_retry_delay(response, attempt))
    raise FetchError(f"{url}: {last_error}")


def get_json(client: httpx.Client, url: str, params: dict[str, Any] | None = None) -> Any:
    response = get(client, url, params)
    try:
        return response.json()
    except ValueError as exc:
        raise FetchError(f"{url}: geçersiz JSON") from exc
