"""Fiyat verisinin tazelik kuralları.

Bayatlamış veri kullanıcıya güncelmiş gibi gösterilmez:
- ``FRESH``: SLA içinde doğrulanmış, listelerde ve "en ucuz" hesabında kullanılır.
- ``STALE``: SLA aşılmış; listelerden çıkar, detayda uyarıyla gösterilir.
- ``UNAVAILABLE``: uzun süredir doğrulanamamış; gösterilmez.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from enum import StrEnum

DEFAULT_UNAVAILABLE_AFTER = timedelta(days=7)


class FreshnessStatus(StrEnum):
    FRESH = "fresh"
    STALE = "stale"
    UNAVAILABLE = "unavailable"


def evaluate_freshness(
    last_verified_at: datetime,
    now: datetime,
    sla: timedelta,
    unavailable_after: timedelta = DEFAULT_UNAVAILABLE_AFTER,
) -> FreshnessStatus:
    """Son doğrulama zamanına göre tazelik durumunu döndürür."""
    if last_verified_at.tzinfo is None or now.tzinfo is None:
        raise ValueError("Zaman damgaları saat dilimi içermeli (timezone-aware)")
    if sla <= timedelta(0):
        raise ValueError("SLA pozitif olmalı")
    if unavailable_after <= sla:
        raise ValueError("unavailable_after, SLA'dan büyük olmalı")

    age = now - last_verified_at
    if age < timedelta(0):
        # Saat kayması: gelecekteki bir doğrulama zamanı taze kabul edilir.
        return FreshnessStatus.FRESH
    if age <= sla:
        return FreshnessStatus.FRESH
    if age <= unavailable_after:
        return FreshnessStatus.STALE
    return FreshnessStatus.UNAVAILABLE
