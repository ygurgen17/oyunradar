from decimal import Decimal

import pytest

from oyunradar_core.domain.discount import (
    DISCOUNT_BUCKETS,
    bucket_for,
    bucket_range,
    compute_discount_percent,
    is_consistent_with_reported,
)


@pytest.mark.parametrize(
    ("base", "final", "expected"),
    [
        ("100.00", "100.00", 0),
        ("100.00", "50.00", 50),
        ("59.99", "14.99", 75),  # 75.0125 → 75
        ("19.99", "0.00", 100),
        ("10.00", "9.01", 9),  # 9.9 aşağı yuvarlanır
        ("0.00", "0.00", 0),
        ("10.00", "12.00", 0),  # zam indirim değildir
    ],
)
def test_compute_discount_percent(base: str, final: str, expected: int) -> None:
    assert compute_discount_percent(Decimal(base), Decimal(final)) == expected


def test_negative_prices_rejected() -> None:
    with pytest.raises(ValueError):
        compute_discount_percent(Decimal("-1"), Decimal("0"))


@pytest.mark.parametrize(
    ("percent", "bucket"),
    [(0, None), (9, None), (10, 10), (19, 10), (55, 50), (89, 80), (90, 90), (100, 90)],
)
def test_bucket_for(percent: int, bucket: int | None) -> None:
    assert bucket_for(percent) == bucket


@pytest.mark.parametrize("percent", [-1, 101])
def test_bucket_for_out_of_range(percent: int) -> None:
    with pytest.raises(ValueError):
        bucket_for(percent)


def test_bucket_ranges_cover_10_to_100_without_gaps() -> None:
    covered = [
        p for b in DISCOUNT_BUCKETS for p in range(bucket_range(b)[0], bucket_range(b)[1] + 1)
    ]
    assert covered == list(range(10, 101))


def test_bucket_range_invalid() -> None:
    with pytest.raises(ValueError):
        bucket_range(15)


def test_consistency_check() -> None:
    assert is_consistent_with_reported(75, 75)
    assert is_consistent_with_reported(75, 76)
    assert not is_consistent_with_reported(75, 80)
    assert is_consistent_with_reported(75, None)
