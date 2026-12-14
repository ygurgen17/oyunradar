"""Kaynak parser'larının ortak yardımcıları."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


class ParseError(ValueError):
    """Kaynak yanıtı beklenen yapıda değil."""


def as_dict(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ParseError(f"{context}: nesne bekleniyordu")
    return value


def as_list(value: Any, context: str) -> list[Any]:
    if not isinstance(value, list):
        raise ParseError(f"{context}: liste bekleniyordu")
    return value


def decimal_or_none(value: Any) -> Decimal | None:
    if value is None or isinstance(value, bool | float):
        # Float bilinçli reddedilir; mağazalar tutarı metin veya kuruş cinsinden verir.
        return None
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        return None
    return result if result.is_finite() and result >= 0 else None


def parse_iso_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def non_empty_str(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def https_url(value: Any) -> str | None:
    text = non_empty_str(value)
    if text is None:
        return None
    if text.startswith("//"):
        text = "https:" + text
    return text if text.startswith("https://") else None
