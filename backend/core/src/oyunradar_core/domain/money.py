"""Para birimi ve tutar işlemleri.

Tutarlar her zaman ``Decimal`` olarak ve kuruş (0,01) hassasiyetinde tutulur;
``float`` kabul edilmez.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


class MoneyError(ValueError):
    """Geçersiz tutar veya para birimi."""


def quantize(amount: Decimal) -> Decimal:
    """Tutarı kuruş hassasiyetine yuvarlar (yarım yukarı)."""
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if isinstance(self.amount, float) or not isinstance(self.amount, Decimal):
            raise MoneyError("Tutar Decimal olmalı")
        if not self.amount.is_finite():
            raise MoneyError("Tutar sonlu olmalı")
        if self.amount < 0:
            raise MoneyError("Tutar negatif olamaz")
        if not _CURRENCY_RE.match(self.currency):
            raise MoneyError(f"Geçersiz ISO 4217 para birimi: {self.currency!r}")
        object.__setattr__(self, "amount", quantize(self.amount))

    @classmethod
    def parse(cls, amount: str | int | Decimal, currency: str) -> Money:
        """Metin veya tam sayıdan Money üretir. Float kabul etmez."""
        if isinstance(amount, float):
            raise MoneyError("Float tutar kabul edilmez")
        try:
            value = Decimal(amount)
        except (InvalidOperation, ValueError) as exc:
            raise MoneyError(f"Geçersiz tutar: {amount!r}") from exc
        return cls(value, currency.upper())

    @classmethod
    def from_minor_units(cls, minor: int, currency: str, exponent: int = 2) -> Money:
        """Kuruş/cent cinsinden tam sayıdan Money üretir (ör. Steam 1999 → 19.99)."""
        if exponent < 0:
            raise MoneyError("Üs negatif olamaz")
        return cls(Decimal(minor).scaleb(-exponent), currency.upper())

    @property
    def is_zero(self) -> bool:
        return self.amount == 0

    def convert(self, rate: Decimal, target_currency: str) -> Money:
        """``rate`` = 1 birim kaynak paranın hedef para cinsinden değeri."""
        if not isinstance(rate, Decimal) or rate <= 0:
            raise MoneyError("Kur pozitif bir Decimal olmalı")
        return Money(self.amount * rate, target_currency.upper())
