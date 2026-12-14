"""``price_history`` için aylık bölüm (partition) yönetimi.

Fiyat geçmişi asla silinmez; tablo ``valid_from`` üzerinden aylık bölünür.
Bakım görevi ileriye dönük bölümleri önceden oluşturur. Herhangi bir sebeple
bölümü olmayan bir aya yazılırsa satır ``price_history_default`` bölümüne düşer
ve veri kaybolmaz; ancak o ay için bölüm oluşturmak artık mümkün olmaz, bu
yüzden ``default_partition_row_count`` izlenmelidir.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

PARENT_TABLE = "price_history"
DEFAULT_PARTITION = "price_history_default"


def month_start(day: date) -> date:
    return day.replace(day=1)


def add_months(day: date, months: int) -> date:
    """Ayın ilk gününü ``months`` ay ileri/geri taşır."""
    index = day.year * 12 + (day.month - 1) + months
    return date(index // 12, index % 12 + 1, 1)


def partition_name(month: date) -> str:
    return f"{PARENT_TABLE}_{month.year:04d}_{month.month:02d}"


def create_partition_sql(month: date) -> str:
    """Tek bir ay için idempotent CREATE TABLE ifadesi."""
    start = month_start(month)
    end = add_months(start, 1)
    return (
        f"CREATE TABLE IF NOT EXISTS {partition_name(start)} "
        f"PARTITION OF {PARENT_TABLE} "
        f"FOR VALUES FROM ('{start.isoformat()}') TO ('{end.isoformat()}')"
    )


async def ensure_partitions(
    conn: AsyncConnection, from_month: date, months_ahead: int
) -> list[str]:
    """``from_month`` dahil ``months_ahead`` ay ileriye kadar bölümleri oluşturur.

    Oluşturulan veya zaten var olan bölüm adlarını döndürür.
    """
    if months_ahead < 0:
        raise ValueError("months_ahead negatif olamaz")
    start = month_start(from_month)
    names: list[str] = []
    for offset in range(months_ahead + 1):
        month = add_months(start, offset)
        await conn.execute(text(create_partition_sql(month)))
        names.append(partition_name(month))
    return names


async def default_partition_row_count(conn: AsyncConnection) -> int:
    """Varsayılan bölüme düşmüş satır sayısı; 0'dan büyükse alarm üretilmeli."""
    result = await conn.execute(text(f"SELECT count(*) FROM {DEFAULT_PARTITION}"))  # noqa: S608
    return int(result.scalar_one())
