"""Deklaratif taban ve ortak kolon tipleri."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from sqlalchemy import CHAR, DateTime, MetaData, Numeric, func
from sqlalchemy.orm import DeclarativeBase, mapped_column

# Alembic'in kararlı kısıt adları üretmesi için adlandırma kuralı.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# Ortak tipler
Price = Annotated[Decimal, mapped_column(Numeric(12, 2))]
CurrencyCode = Annotated[str, mapped_column(CHAR(3))]
RegionCode = Annotated[str, mapped_column(CHAR(2))]
CreatedAt = Annotated[
    datetime,
    mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False),
]
Timestamp = Annotated[datetime, mapped_column(DateTime(timezone=True))]
