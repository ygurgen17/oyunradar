from datetime import UTC, datetime, timedelta

import pytest

from oyunradar_core.domain.freshness import FreshnessStatus, evaluate_freshness

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
SLA = timedelta(hours=6)


@pytest.mark.parametrize(
    ("age", "expected"),
    [
        (timedelta(0), FreshnessStatus.FRESH),
        (timedelta(hours=6), FreshnessStatus.FRESH),
        (timedelta(hours=6, seconds=1), FreshnessStatus.STALE),
        (timedelta(days=7), FreshnessStatus.STALE),
        (timedelta(days=7, seconds=1), FreshnessStatus.UNAVAILABLE),
        (-timedelta(minutes=5), FreshnessStatus.FRESH),
    ],
)
def test_evaluate_freshness(age: timedelta, expected: FreshnessStatus) -> None:
    assert evaluate_freshness(NOW - age, NOW, SLA) is expected


def test_naive_datetimes_rejected() -> None:
    naive = datetime(2026, 12, 15, 12, 0)  # noqa: DTZ001
    with pytest.raises(ValueError):
        evaluate_freshness(naive, NOW, SLA)


def test_invalid_windows_rejected() -> None:
    with pytest.raises(ValueError):
        evaluate_freshness(NOW, NOW, timedelta(0))
    with pytest.raises(ValueError):
        evaluate_freshness(NOW, NOW, SLA, unavailable_after=SLA)
