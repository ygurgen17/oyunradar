"""Katalog: mağazalar, kanonik oyunlar, mağaza ürünleri ve eşleştirme kuyruğu."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from oyunradar_core.db.base import Base, CreatedAt, CurrencyCode, Timestamp
from oyunradar_core.db.models.enums import (
    MatchDecision,
    MatchStatus,
    ProductType,
    TrackingTier,
    str_enum,
)


class Store(Base):
    __tablename__ = "stores"
    __table_args__ = (
        CheckConstraint("hot_sla_minutes > 0", name="hot_sla_positive"),
        CheckConstraint("long_tail_sla_minutes >= hot_sla_minutes", name="long_tail_sla_gte_hot"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(64))
    base_url: Mapped[str] = mapped_column(String(255))
    # Türkiye bölgesinde mağazanın fiyat verdiği para birimi (Steam: USD, Epic/GOG: TRY).
    tr_currency: Mapped[CurrencyCode]
    hot_sla_minutes: Mapped[int] = mapped_column(Integer)
    long_tail_sla_minutes: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")
    created_at: Mapped[CreatedAt]

    products: Mapped[list[StoreProduct]] = relationship(back_populates="store")


class Game(Base):
    """Kanonik oyun: aynı oyunun farklı mağazalardaki kayıtları burada birleşir."""

    __tablename__ = "games"
    __table_args__ = (
        Index(
            "ix_games_normalized_title_trgm",
            "normalized_title",
            postgresql_using="gin",
            postgresql_ops={"normalized_title": "gin_trgm_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True)
    title: Mapped[str] = mapped_column(String(300))
    normalized_title: Mapped[str] = mapped_column(String(300))
    cover_url: Mapped[str | None] = mapped_column(String(500))
    release_date: Mapped[date | None] = mapped_column(Date)
    developer: Mapped[str | None] = mapped_column(String(200))
    steam_app_id: Mapped[int | None] = mapped_column(Integer, unique=True)
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[CreatedAt] = mapped_column(onupdate=func.now())

    products: Mapped[list[StoreProduct]] = relationship(back_populates="game")


class StoreProduct(Base):
    """Bir mağazadaki ürün kaydı (oyun, DLC, paket, özel sürüm)."""

    __tablename__ = "store_products"
    __table_args__ = (
        UniqueConstraint("store_id", "external_id"),
        CheckConstraint(
            "match_confidence IS NULL OR (match_confidence >= 0 AND match_confidence <= 1)",
            name="match_confidence_range",
        ),
        Index("ix_store_products_game_id", "game_id"),
        Index("ix_store_products_store_tier", "store_id", "tracking_tier"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="RESTRICT"))
    external_id: Mapped[str] = mapped_column(String(128))
    title: Mapped[str] = mapped_column(String(300))
    normalized_title: Mapped[str] = mapped_column(String(300))
    product_type: Mapped[ProductType] = mapped_column(str_enum(ProductType, "product_type"))
    store_url: Mapped[str] = mapped_column(String(500))
    game_id: Mapped[int | None] = mapped_column(ForeignKey("games.id", ondelete="SET NULL"))
    match_status: Mapped[MatchStatus] = mapped_column(
        str_enum(MatchStatus, "match_status"), server_default=MatchStatus.UNMATCHED.value
    )
    match_confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    tracking_tier: Mapped[TrackingTier] = mapped_column(
        str_enum(TrackingTier, "tracking_tier"), server_default=TrackingTier.LONG_TAIL.value
    )
    first_seen_at: Mapped[CreatedAt]
    last_seen_at: Mapped[CreatedAt]

    store: Mapped[Store] = relationship(back_populates="products")
    game: Mapped[Game | None] = relationship(back_populates="products")


class MatchCandidate(Base):
    """Otomatik bağlanamayan eşleştirmeler için yönetici onay kuyruğu."""

    __tablename__ = "match_candidates"
    __table_args__ = (
        UniqueConstraint("store_product_id", "candidate_game_id"),
        CheckConstraint("score >= 0 AND score <= 1", name="score_range"),
        Index(
            "ix_match_candidates_pending",
            "created_at",
            postgresql_where="decision = 'pending'",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    store_product_id: Mapped[int] = mapped_column(
        ForeignKey("store_products.id", ondelete="CASCADE")
    )
    candidate_game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"))
    score: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    reason: Mapped[str] = mapped_column(Text)
    decision: Mapped[MatchDecision] = mapped_column(
        str_enum(MatchDecision, "match_decision"), server_default=MatchDecision.PENDING.value
    )
    decided_by: Mapped[str | None] = mapped_column(String(128))
    decided_at: Mapped[Timestamp | None]
    created_at: Mapped[CreatedAt]
