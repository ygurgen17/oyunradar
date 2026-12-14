"""Başlangıç şeması: katalog, fiyatlar, demo cihaz modeli, operasyon kayıtları.

Revision ID: 0001
Revises:
Create Date: 2026-12-14 23:23:32.459423+00:00
"""

from collections.abc import Sequence
from datetime import date

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from oyunradar_core.db.partitions import DEFAULT_PARTITION, add_months, create_partition_sql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# price_history için ilk bölümler: Aralık 2026'dan itibaren 13 ay.
# Sonraki aylar bakım görevi (ensure_partitions) tarafından önceden oluşturulur.
FIRST_PARTITION_MONTH = date(2026, 12, 1)
INITIAL_PARTITION_COUNT = 13

# Mağaza tanımları. TR para birimleri Aralık 2026 itibarıyla doğrulanmıştır:
# Steam Türkiye'yi Kasım 2023'te MENA-USD bölgesine taşıdı; Epic TRY kabul eder;
# GOG Haziran 2026'dan beri TRY ve bölgesel fiyat sunar.
STORES = [
    {
        "id": 1,
        "code": "steam",
        "name": "Steam",
        "base_url": "https://store.steampowered.com",
        "tr_currency": "USD",
        "hot_sla_minutes": 360,
        "long_tail_sla_minutes": 2160,
    },
    {
        "id": 2,
        "code": "epic",
        "name": "Epic Games Store",
        "base_url": "https://store.epicgames.com",
        "tr_currency": "TRY",
        "hot_sla_minutes": 360,
        "long_tail_sla_minutes": 2160,
    },
    {
        "id": 3,
        "code": "gog",
        "name": "GOG",
        "base_url": "https://www.gog.com",
        "tr_currency": "TRY",
        "hot_sla_minutes": 360,
        "long_tail_sla_minutes": 2160,
    },
]


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.create_table(
        "devices",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "platform",
            sa.Enum(
                "android",
                "ios",
                name="device_platform",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("fcm_token", sa.String(length=512), nullable=True),
        sa.Column("notifications_enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("app_version", sa.String(length=32), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_devices")),
        sa.UniqueConstraint("fcm_token", name=op.f("uq_devices_fcm_token")),
    )
    op.create_table(
        "exchange_rates",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("rate_date", sa.Date(), nullable=False),
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column("try_rate", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("source", sa.String(length=32), server_default="tcmb", nullable=False),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("try_rate > 0", name=op.f("ck_exchange_rates_try_rate_positive")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exchange_rates")),
        sa.UniqueConstraint(
            "rate_date",
            "currency",
            "source",
            name=op.f("uq_exchange_rates_rate_date_currency_source"),
        ),
    )
    op.create_table(
        "games",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("slug", sa.String(length=200), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("normalized_title", sa.String(length=300), nullable=False),
        sa.Column("cover_url", sa.String(length=500), nullable=True),
        sa.Column("release_date", sa.Date(), nullable=True),
        sa.Column("developer", sa.String(length=200), nullable=True),
        sa.Column("steam_app_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_games")),
        sa.UniqueConstraint("slug", name=op.f("uq_games_slug")),
        sa.UniqueConstraint("steam_app_id", name=op.f("uq_games_steam_app_id")),
    )
    op.create_index(
        "ix_games_normalized_title_trgm",
        "games",
        ["normalized_title"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"normalized_title": "gin_trgm_ops"},
    )
    op.create_table(
        "stores",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("base_url", sa.String(length=255), nullable=False),
        sa.Column("tr_currency", sa.CHAR(length=3), nullable=False),
        sa.Column("hot_sla_minutes", sa.Integer(), nullable=False),
        sa.Column("long_tail_sla_minutes", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("hot_sla_minutes > 0", name=op.f("ck_stores_hot_sla_positive")),
        sa.CheckConstraint(
            "long_tail_sla_minutes >= hot_sla_minutes", name=op.f("ck_stores_long_tail_sla_gte_hot")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stores")),
        sa.UniqueConstraint("code", name=op.f("uq_stores_code")),
    )
    op.create_table(
        "collector_runs",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("store_id", sa.SmallInteger(), nullable=True),
        sa.Column("job", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "running",
                "succeeded",
                "partial",
                "failed",
                name="run_status",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default="running",
            nullable=False,
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("items_seen", sa.Integer(), server_default="0", nullable=False),
        sa.Column("items_changed", sa.Integer(), server_default="0", nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "finished_at IS NULL OR finished_at >= started_at",
            name=op.f("ck_collector_runs_finished_after_start"),
        ),
        sa.CheckConstraint(
            "items_seen >= 0 AND items_changed >= 0",
            name=op.f("ck_collector_runs_counts_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["store_id"],
            ["stores.id"],
            name=op.f("fk_collector_runs_store_id_stores"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_collector_runs")),
    )
    op.create_index(
        "ix_collector_runs_store_job_started",
        "collector_runs",
        ["store_id", "job", "started_at"],
        unique=False,
    )
    op.create_table(
        "favorites",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("device_id", sa.UUID(), nullable=False),
        sa.Column("game_id", sa.BigInteger(), nullable=False),
        sa.Column("notify_on_any_drop", sa.Boolean(), server_default="false", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_favorites_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["game_id"], ["games.id"], name=op.f("fk_favorites_game_id_games"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_favorites")),
        sa.UniqueConstraint("device_id", "game_id", name=op.f("uq_favorites_device_id_game_id")),
    )
    op.create_index("ix_favorites_game_id", "favorites", ["game_id"], unique=False)
    op.create_table(
        "notifications",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("device_id", sa.UUID(), nullable=False),
        sa.Column(
            "type",
            sa.Enum(
                "price_alert",
                "favorite_price_drop",
                "free_game",
                name="notification_type",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("game_id", sa.BigInteger(), nullable=True),
        sa.Column("dedupe_key", sa.String(length=200), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fcm_message_id", sa.String(length=200), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_notifications_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["game_id"],
            ["games.id"],
            name=op.f("fk_notifications_game_id_games"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
        sa.UniqueConstraint("dedupe_key", name=op.f("uq_notifications_dedupe_key")),
    )
    op.create_index(
        "ix_notifications_device_created",
        "notifications",
        ["device_id", "created_at"],
        unique=False,
    )
    op.create_table(
        "price_alerts",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("device_id", sa.UUID(), nullable=False),
        sa.Column("game_id", sa.BigInteger(), nullable=False),
        sa.Column("target_price_try", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("store_ids", sa.ARRAY(sa.SmallInteger()), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_triggered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_triggered_price_try", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.CheckConstraint(
            "target_price_try > 0", name=op.f("ck_price_alerts_target_price_positive")
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_price_alerts_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["game_id"],
            ["games.id"],
            name=op.f("fk_price_alerts_game_id_games"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_price_alerts")),
    )
    op.create_index(
        "ix_price_alerts_active_game",
        "price_alerts",
        ["game_id"],
        unique=False,
        postgresql_where="is_active",
    )
    op.create_index("ix_price_alerts_device_id", "price_alerts", ["device_id"], unique=False)
    op.create_table(
        "store_products",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("store_id", sa.SmallInteger(), nullable=False),
        sa.Column("external_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("normalized_title", sa.String(length=300), nullable=False),
        sa.Column(
            "product_type",
            sa.Enum(
                "game",
                "dlc",
                "bundle",
                "edition",
                "software",
                name="product_type",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("store_url", sa.String(length=500), nullable=False),
        sa.Column("game_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "match_status",
            sa.Enum(
                "unmatched",
                "auto",
                "manual",
                "rejected",
                name="match_status",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default="unmatched",
            nullable=False,
        ),
        sa.Column("match_confidence", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column(
            "tracking_tier",
            sa.Enum(
                "hot",
                "long_tail",
                name="tracking_tier",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default="long_tail",
            nullable=False,
        ),
        sa.Column(
            "first_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "match_confidence IS NULL OR (match_confidence >= 0 AND match_confidence <= 1)",
            name=op.f("ck_store_products_match_confidence_range"),
        ),
        sa.ForeignKeyConstraint(
            ["game_id"],
            ["games.id"],
            name=op.f("fk_store_products_game_id_games"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["store_id"],
            ["stores.id"],
            name=op.f("fk_store_products_store_id_stores"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_store_products")),
        sa.UniqueConstraint(
            "store_id", "external_id", name=op.f("uq_store_products_store_id_external_id")
        ),
    )
    op.create_index("ix_store_products_game_id", "store_products", ["game_id"], unique=False)
    op.create_index(
        "ix_store_products_store_tier",
        "store_products",
        ["store_id", "tracking_tier"],
        unique=False,
    )
    op.create_table(
        "free_promotions",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("store_product_id", sa.BigInteger(), nullable=False),
        sa.Column("region", sa.CHAR(length=2), nullable=False),
        sa.Column(
            "promo_type",
            sa.Enum(
                "free_to_keep",
                "free_weekend",
                name="promo_type",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "first_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "ends_at IS NULL OR ends_at > starts_at",
            name=op.f("ck_free_promotions_ends_after_start"),
        ),
        sa.ForeignKeyConstraint(
            ["source_run_id"],
            ["collector_runs.id"],
            name=op.f("fk_free_promotions_source_run_id_collector_runs"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["store_product_id"],
            ["store_products.id"],
            name=op.f("fk_free_promotions_store_product_id_store_products"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_free_promotions")),
        sa.UniqueConstraint(
            "store_product_id",
            "region",
            "starts_at",
            name=op.f("uq_free_promotions_store_product_id_region_starts_at"),
        ),
    )
    op.create_index(
        "ix_free_promotions_window",
        "free_promotions",
        ["region", "starts_at", "ends_at"],
        unique=False,
    )
    op.create_table(
        "match_candidates",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("store_product_id", sa.BigInteger(), nullable=False),
        sa.Column("candidate_game_id", sa.BigInteger(), nullable=False),
        sa.Column("score", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "decision",
            sa.Enum(
                "pending",
                "accepted",
                "rejected",
                name="match_decision",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("decided_by", sa.String(length=128), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "score >= 0 AND score <= 1", name=op.f("ck_match_candidates_score_range")
        ),
        sa.ForeignKeyConstraint(
            ["candidate_game_id"],
            ["games.id"],
            name=op.f("fk_match_candidates_candidate_game_id_games"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["store_product_id"],
            ["store_products.id"],
            name=op.f("fk_match_candidates_store_product_id_store_products"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_match_candidates")),
        sa.UniqueConstraint(
            "store_product_id",
            "candidate_game_id",
            name=op.f("uq_match_candidates_store_product_id_candidate_game_id"),
        ),
    )
    op.create_index(
        "ix_match_candidates_pending",
        "match_candidates",
        ["created_at"],
        unique=False,
        postgresql_where="decision = 'pending'",
    )
    op.create_table(
        "price_history",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("store_product_id", sa.BigInteger(), nullable=False),
        sa.Column("region", sa.CHAR(length=2), nullable=False),
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column("base_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("final_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount_percent", sa.SmallInteger(), nullable=False),
        sa.Column("valid_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_run_id", sa.BigInteger(), nullable=True),
        sa.CheckConstraint(
            "base_price >= 0", name=op.f("ck_price_history_base_price_non_negative")
        ),
        sa.CheckConstraint(
            "discount_percent >= 0 AND discount_percent <= 100",
            name=op.f("ck_price_history_discount_percent_range"),
        ),
        sa.CheckConstraint(
            "final_price >= 0", name=op.f("ck_price_history_final_price_non_negative")
        ),
        sa.CheckConstraint(
            "valid_to IS NULL OR valid_to >= valid_from", name=op.f("ck_price_history_valid_range")
        ),
        sa.ForeignKeyConstraint(
            ["source_run_id"],
            ["collector_runs.id"],
            name=op.f("fk_price_history_source_run_id_collector_runs"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["store_product_id"],
            ["store_products.id"],
            name=op.f("fk_price_history_store_product_id_store_products"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", "valid_from", name=op.f("pk_price_history")),
        postgresql_partition_by="RANGE (valid_from)",
    )
    op.create_index(
        "ix_price_history_open",
        "price_history",
        ["store_product_id", "region"],
        unique=False,
        postgresql_where="valid_to IS NULL",
    )
    op.create_index(
        "ix_price_history_product_region_from",
        "price_history",
        ["store_product_id", "region", sa.literal_column("valid_from DESC")],
        unique=False,
    )
    op.execute(f"CREATE TABLE {DEFAULT_PARTITION} PARTITION OF price_history DEFAULT")
    for offset in range(INITIAL_PARTITION_COUNT):
        op.execute(create_partition_sql(add_months(FIRST_PARTITION_MONTH, offset)))
    op.create_table(
        "raw_snapshots",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("collector_run_id", sa.BigInteger(), nullable=False),
        sa.Column("store_id", sa.SmallInteger(), nullable=True),
        sa.Column("object_key", sa.String(length=500), nullable=False),
        sa.Column("sha256", sa.CHAR(length=64), nullable=False),
        sa.Column("byte_size", sa.BigInteger(), nullable=False),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("byte_size >= 0", name=op.f("ck_raw_snapshots_byte_size_non_negative")),
        sa.ForeignKeyConstraint(
            ["collector_run_id"],
            ["collector_runs.id"],
            name=op.f("fk_raw_snapshots_collector_run_id_collector_runs"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["store_id"],
            ["stores.id"],
            name=op.f("fk_raw_snapshots_store_id_stores"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_raw_snapshots")),
        sa.UniqueConstraint("object_key", name=op.f("uq_raw_snapshots_object_key")),
    )
    op.create_index("ix_raw_snapshots_run_id", "raw_snapshots", ["collector_run_id"], unique=False)
    op.create_table(
        "store_offers",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("store_product_id", sa.BigInteger(), nullable=False),
        sa.Column("region", sa.CHAR(length=2), nullable=False),
        sa.Column("currency", sa.CHAR(length=3), nullable=False),
        sa.Column("base_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("final_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount_percent", sa.SmallInteger(), nullable=False),
        sa.Column("is_free", sa.Boolean(), nullable=False),
        sa.Column("price_try", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("fx_rate_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "stale",
                "unavailable",
                name="offer_status",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default="active",
            nullable=False,
        ),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "currency = 'TRY' OR price_try IS NULL OR fx_rate_id IS NOT NULL",
            name=op.f("ck_store_offers_converted_price_has_rate"),
        ),
        sa.CheckConstraint("base_price >= 0", name=op.f("ck_store_offers_base_price_non_negative")),
        sa.CheckConstraint(
            "discount_percent >= 0 AND discount_percent <= 100",
            name=op.f("ck_store_offers_discount_percent_range"),
        ),
        sa.CheckConstraint(
            "final_price >= 0", name=op.f("ck_store_offers_final_price_non_negative")
        ),
        sa.CheckConstraint(
            "price_try IS NULL OR price_try >= 0",
            name=op.f("ck_store_offers_price_try_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["fx_rate_id"],
            ["exchange_rates.id"],
            name=op.f("fk_store_offers_fx_rate_id_exchange_rates"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["store_product_id"],
            ["store_products.id"],
            name=op.f("fk_store_offers_store_product_id_store_products"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_store_offers")),
        sa.UniqueConstraint(
            "store_product_id", "region", name=op.f("uq_store_offers_store_product_id_region")
        ),
    )
    op.create_index(
        "ix_store_offers_active_discount",
        "store_offers",
        ["region", sa.literal_column("discount_percent DESC")],
        unique=False,
        postgresql_where="status = 'active'",
    )
    op.create_index(
        "ix_store_offers_free",
        "store_offers",
        ["region"],
        unique=False,
        postgresql_where="is_free AND status = 'active'",
    )
    op.create_index(
        "ix_store_offers_last_verified", "store_offers", ["last_verified_at"], unique=False
    )
    op.create_table(
        "game_price_stats",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("game_id", sa.BigInteger(), nullable=False),
        sa.Column("store_id", sa.SmallInteger(), nullable=True),
        sa.Column("region", sa.CHAR(length=2), nullable=False),
        sa.Column("lowest_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("lowest_currency", sa.CHAR(length=3), nullable=False),
        sa.Column("lowest_price_try", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("lowest_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("current_best_offer_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "lowest_price >= 0", name=op.f("ck_game_price_stats_lowest_price_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["current_best_offer_id"],
            ["store_offers.id"],
            name=op.f("fk_game_price_stats_current_best_offer_id_store_offers"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["game_id"],
            ["games.id"],
            name=op.f("fk_game_price_stats_game_id_games"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["store_id"],
            ["stores.id"],
            name=op.f("fk_game_price_stats_store_id_stores"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_game_price_stats")),
        sa.UniqueConstraint(
            "game_id",
            "store_id",
            "region",
            name=op.f("uq_game_price_stats_game_id_store_id_region"),
            postgresql_nulls_not_distinct=True,
        ),
    )

    stores_table = sa.table(
        "stores",
        sa.column("id", sa.SmallInteger),
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("base_url", sa.String),
        sa.column("tr_currency", sa.String),
        sa.column("hot_sla_minutes", sa.Integer),
        sa.column("long_tail_sla_minutes", sa.Integer),
    )
    op.bulk_insert(stores_table, STORES)


def downgrade() -> None:
    # Bölümler ana tabloyla birlikte silinir. pg_trgm başka şemalarca da kullanılabileceği
    # için kaldırılmaz.
    op.drop_table("game_price_stats")
    op.drop_index("ix_store_offers_last_verified", table_name="store_offers")
    op.drop_index(
        "ix_store_offers_free",
        table_name="store_offers",
        postgresql_where="is_free AND status = 'active'",
    )
    op.drop_index(
        "ix_store_offers_active_discount",
        table_name="store_offers",
        postgresql_where="status = 'active'",
    )
    op.drop_table("store_offers")
    op.drop_index("ix_raw_snapshots_run_id", table_name="raw_snapshots")
    op.drop_table("raw_snapshots")
    op.drop_index("ix_price_history_product_region_from", table_name="price_history")
    op.drop_index(
        "ix_price_history_open", table_name="price_history", postgresql_where="valid_to IS NULL"
    )
    op.drop_table("price_history")
    op.drop_index(
        "ix_match_candidates_pending",
        table_name="match_candidates",
        postgresql_where="decision = 'pending'",
    )
    op.drop_table("match_candidates")
    op.drop_index("ix_free_promotions_window", table_name="free_promotions")
    op.drop_table("free_promotions")
    op.drop_index("ix_store_products_store_tier", table_name="store_products")
    op.drop_index("ix_store_products_game_id", table_name="store_products")
    op.drop_table("store_products")
    op.drop_index("ix_price_alerts_device_id", table_name="price_alerts")
    op.drop_index(
        "ix_price_alerts_active_game", table_name="price_alerts", postgresql_where="is_active"
    )
    op.drop_table("price_alerts")
    op.drop_index("ix_notifications_device_created", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_favorites_game_id", table_name="favorites")
    op.drop_table("favorites")
    op.drop_index("ix_collector_runs_store_job_started", table_name="collector_runs")
    op.drop_table("collector_runs")
    op.drop_table("stores")
    op.drop_index(
        "ix_games_normalized_title_trgm",
        table_name="games",
        postgresql_using="gin",
        postgresql_ops={"normalized_title": "gin_trgm_ops"},
    )
    op.drop_table("games")
    op.drop_table("exchange_rates")
    op.drop_table("devices")
