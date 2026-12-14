from datetime import date

import pytest

from oyunradar_core.db.partitions import add_months, create_partition_sql, partition_name


@pytest.mark.parametrize(
    ("start", "months", "expected"),
    [
        (date(2026, 12, 1), 1, date(2027, 1, 1)),
        (date(2026, 12, 1), 13, date(2028, 1, 1)),
        (date(2027, 1, 1), -1, date(2026, 12, 1)),
        (date(2026, 6, 1), 0, date(2026, 6, 1)),
    ],
)
def test_add_months(start: date, months: int, expected: date) -> None:
    assert add_months(start, months) == expected


def test_partition_sql_spans_one_month() -> None:
    sql = create_partition_sql(date(2026, 12, 17))
    assert partition_name(date(2026, 12, 1)) == "price_history_2026_12"
    assert "price_history_2026_12" in sql
    assert "FROM ('2026-12-01') TO ('2027-01-01')" in sql
    assert sql.startswith("CREATE TABLE IF NOT EXISTS")
