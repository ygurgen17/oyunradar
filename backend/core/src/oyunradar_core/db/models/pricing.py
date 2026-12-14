"""Fiyatlar: güncel teklifler, append-only fiyat geçmişi, kampanyalar, kurlar."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    PrimaryKeyConstraint,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from oyunradar_core.db.base import Base, CreatedAt, CurrencyCode, Price, RegionCode, Timestamp
from oyunradar_core.db.models.enums import OfferStatus, PromoType, str_enum


def _price_checks() -> tuple[CheckConstraint, ...]:
    """Her tablo kendi kısıt nesnelerini almalı; nesneler tablolar arasında paylaşılamaz."""
    return (
        CheckConstraint("base_price >= 0", name="base_price_non_negative"),
        CheckConstraint("final_price >= 0", name="final_price_non_negative"),
        CheckConstraint(
            "discount_percent >= 0 AND discount_percent <= 100", name="discount_percent_range"
        ),
    )


class ExchangeRate(Base):
    """TCMB döviz kurları: 1 birim ``currency`` = ``try_rate`` TL."""

    __tablename__ = "exchange_rates"
    __table_args__ = (
        UniqueConstraint("rate_date", "currency", "source"),
        CheckConstraint("try_rate > 0", name="try_rate_positive"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    rate_date: Mapped[date] = mapped_column(Date)
    currency: Mapped[CurrencyCode]
    try_rate: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    source: Mapped[str] = mapped_column(String(32), server_default="tcmb")
    fetched_at: Mapped[CreatedAt]


class StoreOffer(Base):
    """Bir ürünün bölge başına GÜNCEL fiyat durumu (tek satır)."""

    __tablename__ = "store_offers"
    __table_args__ = (
        UniqueConstraint("store_product_id", "region"),
        *_price_checks(),
        CheckConstraint("price_try IS NULL OR price_try >= 0", name="price_try_non_negative"),
        CheckConstraint(
            "currency = 'TRY' OR price_try IS NULL OR fx_rate_id IS NOT NULL",
            name="converted_price_has_rate",
        ),
        Index(
            "ix_store_offers_active_discount",
            "region",
            text("discount_percent DESC"),
            postgresql_where="status = 'active'",
        ),
        Index("ix_store_offers_free", "region", postgresql_where="is_free AND status = 'active'"),
        Index("ix_store_offers_last_verified", "last_verified_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    store_product_id: Mapped[int] = mapped_column(
        ForeignKey("store_products.id", ondelete="CASCADE")
    )
    region: Mapped[RegionCode]
    currency: Mapped[CurrencyCode]
    base_price: Mapped[Price]
    final_price: Mapped[Price]
    discount_percent: Mapped[int] = mapped_column(SmallInteger)
    is_free: Mapped[bool] = mapped_column(Boolean)
    # TL karşılığı. Para birimi TRY ise final_price'a eşittir; değilse fx_rate_id ile çevrilmiştir.
    price_try: Mapped[Price | None]
    fx_rate_id: Mapped[int | None] = mapped_column(
        ForeignKey("exchange_rates.id", ondelete="RESTRICT")
    )
    status: Mapped[OfferStatus] = mapped_column(
        str_enum(OfferStatus, "offer_status"), server_default=OfferStatus.ACTIVE.value
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PriceHistory(Base):
    """Append-only fiyat değişim günlüğü. Satırlar silinmez; yalnızca ``valid_to`` kapatılır.

    ``valid_from`` üzerinden aylık bölümlenmiştir (bkz. ``db.partitions``). Bölümlü
    tabloda birincil anahtar bölüm anahtarını içermek zorundadır.
    """

    __tablename__ = "price_history"
    __table_args__ = (
        PrimaryKeyConstraint("id", "valid_from"),
        *_price_checks(),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="valid_range"),
        Index(
            "ix_price_history_product_region_from",
            "store_product_id",
            "region",
            text("valid_from DESC"),
        ),
        Index(
            "ix_price_history_open",
            "store_product_id",
            "region",
            postgresql_where="valid_to IS NULL",
        ),
        {"postgresql_partition_by": "RANGE (valid_from)"},
    )

    id: Mapped[int] = mapped_column(BigInteger, autoincrement=True)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    store_product_id: Mapped[int] = mapped_column(
        ForeignKey("store_products.id", ondelete="RESTRICT")
    )
    region: Mapped[RegionCode]
    currency: Mapped[CurrencyCode]
    base_price: Mapped[Price]
    final_price: Mapped[Price]
    discount_percent: Mapped[int] = mapped_column(SmallInteger)
    valid_to: Mapped[Timestamp | None]
    source_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("collector_runs.id", ondelete="SET NULL")
    )


class FreePromotion(Base):
    """Ücretsiz kampanya: başlangıç ve bitiş tarihiyle."""

    __tablename__ = "free_promotions"
    __table_args__ = (
        UniqueConstraint("store_product_id", "region", "starts_at"),
        CheckConstraint("ends_at IS NULL OR ends_at > starts_at", name="ends_after_start"),
        Index("ix_free_promotions_window", "region", "starts_at", "ends_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    store_product_id: Mapped[int] = mapped_column(
        ForeignKey("store_products.id", ondelete="CASCADE")
    )
    region: Mapped[RegionCode]
    promo_type: Mapped[PromoType] = mapped_column(str_enum(PromoType, "promo_type"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Bazı mağazalar bitiş tarihi vermez; bilinmiyorsa NULL tutulur, uydurulmaz.
    ends_at: Mapped[Timestamp | None]
    source_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("collector_runs.id", ondelete="SET NULL")
    )
    first_seen_at: Mapped[CreatedAt]
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GamePriceStats(Base):
    """Oyun başına en düşük fiyat özeti (okuma hızı için).

    ``store_id`` NULL ise tüm mağazalar genelindeki özettir. En düşük fiyat
    TL karşılığına göre seçilir, orijinal tutar ve para birimi de saklanır.
    """

    __tablename__ = "game_price_stats"
    __table_args__ = (
        UniqueConstraint("game_id", "store_id", "region", postgresql_nulls_not_distinct=True),
        CheckConstraint("lowest_price >= 0", name="lowest_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"))
    store_id: Mapped[int | None] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"))
    region: Mapped[RegionCode]
    lowest_price: Mapped[Price]
    lowest_currency: Mapped[CurrencyCode]
    lowest_price_try: Mapped[Price | None]
    lowest_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    current_best_offer_id: Mapped[int | None] = mapped_column(
        ForeignKey("store_offers.id", ondelete="SET NULL")
    )
    updated_at: Mapped[CreatedAt]
