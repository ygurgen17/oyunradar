from decimal import Decimal

import pytest

from oyunradar_core.domain.money import Money, MoneyError


def test_amount_is_quantized_to_cents_half_up() -> None:
    assert Money(Decimal("10.005"), "TRY").amount == Decimal("10.01")
    assert Money(Decimal("10.004"), "TRY").amount == Decimal("10.00")


def test_parse_from_string_and_int() -> None:
    assert Money.parse("19.99", "usd") == Money(Decimal("19.99"), "USD")
    assert Money.parse(0, "TRY").is_zero


def test_from_minor_units() -> None:
    assert Money.from_minor_units(1999, "USD").amount == Decimal("19.99")
    assert Money.from_minor_units(0, "TRY").is_zero


@pytest.mark.parametrize(
    ("amount", "currency"),
    [
        (Decimal("-1"), "TRY"),
        (Decimal("NaN"), "TRY"),
        (Decimal("Infinity"), "TRY"),
        (Decimal("1"), "TL"),
        (Decimal("1"), "try"),
    ],
)
def test_invalid_money_rejected(amount: Decimal, currency: str) -> None:
    with pytest.raises(MoneyError):
        Money(amount, currency)


def test_float_rejected() -> None:
    with pytest.raises(MoneyError):
        Money(1.5, "TRY")  # type: ignore[arg-type]
    with pytest.raises(MoneyError):
        Money.parse(1.5, "TRY")  # type: ignore[arg-type]


def test_parse_garbage_rejected() -> None:
    with pytest.raises(MoneyError):
        Money.parse("on dokuz", "TRY")


def test_convert_uses_decimal_rate_and_rounds() -> None:
    usd = Money(Decimal("9.99"), "USD")
    converted = usd.convert(Decimal("35.123456"), "TRY")
    assert converted == Money(Decimal("350.88"), "TRY")


@pytest.mark.parametrize("rate", [Decimal("0"), Decimal("-1")])
def test_convert_rejects_non_positive_rate(rate: Decimal) -> None:
    with pytest.raises(MoneyError):
        Money(Decimal("1"), "USD").convert(rate, "TRY")
