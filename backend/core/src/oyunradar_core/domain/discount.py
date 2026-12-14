"""İndirim yüzdesi ve indirim kategorisi hesapları.

İndirim yüzdesi her zaman sistem tarafından hesaplanır; mağazanın bildirdiği
yüzde yalnızca tutarlılık kontrolünde kullanılır.
"""

from __future__ import annotations

from decimal import ROUND_FLOOR, Decimal

# Uygulamadaki kategoriler: %10, %20 … %80 ve %90+
DISCOUNT_BUCKETS: tuple[int, ...] = (10, 20, 30, 40, 50, 60, 70, 80, 90)
TOP_BUCKET = 90


def compute_discount_percent(base_price: Decimal, final_price: Decimal) -> int:
    """Liste fiyatı ile son fiyattan tam sayı indirim yüzdesi hesaplar (aşağı yuvarlar).

    Liste fiyatı 0 ise veya son fiyat liste fiyatından büyükse indirim 0'dır.
    """
    if base_price < 0 or final_price < 0:
        raise ValueError("Fiyatlar negatif olamaz")
    if base_price == 0 or final_price >= base_price:
        return 0
    ratio = (base_price - final_price) / base_price * 100
    return int(ratio.to_integral_value(rounding=ROUND_FLOOR))


def bucket_for(discount_percent: int) -> int | None:
    """İndirimin ait olduğu kategoriyi döndürür; %10 altı için None."""
    if not 0 <= discount_percent <= 100:
        raise ValueError("İndirim yüzdesi 0–100 aralığında olmalı")
    if discount_percent < DISCOUNT_BUCKETS[0]:
        return None
    if discount_percent >= TOP_BUCKET:
        return TOP_BUCKET
    return (discount_percent // 10) * 10


def bucket_range(bucket: int) -> tuple[int, int]:
    """Kategori için kapsayıcı (min, max) yüzde aralığı. %90+ → (90, 100)."""
    if bucket not in DISCOUNT_BUCKETS:
        raise ValueError(f"Geçersiz indirim kategorisi: {bucket}")
    if bucket == TOP_BUCKET:
        return (TOP_BUCKET, 100)
    return (bucket, bucket + 9)


def is_consistent_with_reported(computed: int, reported: int | None, tolerance: int = 1) -> bool:
    """Mağazanın bildirdiği yüzde hesaplananla ``tolerance`` puan içinde mi?

    Mağaza yüzde bildirmiyorsa kontrol edilecek bir şey yoktur, True döner.
    """
    if reported is None:
        return True
    return abs(computed - reported) <= tolerance
