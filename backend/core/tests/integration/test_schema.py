"""Şema kurallarının veritabanı seviyesinde uygulandığını doğrular."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from oyunradar_core.db.partitions import default_partition_row_count, ensure_partitions

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)


async def insert_product(conn: AsyncConnection, external_id: str = "570") -> int:
    result = await conn.execute(
        text(
            "INSERT INTO store_products "
            "(store_id, external_id, title, normalized_title, product_type, store_url) "
            "VALUES (1, :ext, 'Örnek Ürün', 'ornek urun', 'game', :url) "
            "RETURNING id"
        ),
        {"ext": external_id, "url": f"https://store.steampowered.com/app/{external_id}"},
    )
    return int(result.scalar_one())


async def insert_history(conn: AsyncConnection, product_id: int, valid_from: datetime) -> None:
    await conn.execute(
        text(
            "INSERT INTO price_history "
            "(valid_from, store_product_id, region, currency, base_price, final_price, discount_percent) "
            "VALUES (:vf, :pid, 'TR', 'USD', 10.00, 5.00, 50)"
        ),
        {"vf": valid_from, "pid": product_id},
    )


async def test_stores_seeded_with_verified_tr_currencies(conn: AsyncConnection) -> None:
    rows = (await conn.execute(text("SELECT code, tr_currency FROM stores ORDER BY id"))).all()
    assert [tuple(r) for r in rows] == [("steam", "USD"), ("epic", "TRY"), ("gog", "TRY")]


async def test_pg_trgm_available(conn: AsyncConnection) -> None:
    similarity = (
        await conn.execute(text("SELECT similarity('witcher 3', 'witcher 3 wild hunt')"))
    ).scalar_one()
    assert 0 < similarity < 1


async def test_price_history_routes_rows_to_monthly_partition(conn: AsyncConnection) -> None:
    product_id = await insert_product(conn)
    await insert_history(conn, product_id, NOW)
    partition = (
        await conn.execute(
            text("SELECT tableoid::regclass::text FROM price_history WHERE store_product_id = :p"),
            {"p": product_id},
        )
    ).scalar_one()
    assert partition == "price_history_2026_12"
    assert await default_partition_row_count(conn) == 0


async def test_row_outside_partitions_is_kept_in_default(conn: AsyncConnection) -> None:
    product_id = await insert_product(conn)
    await insert_history(conn, product_id, datetime(2031, 1, 1, tzinfo=UTC))
    assert await default_partition_row_count(conn) == 1


async def test_ensure_partitions_is_idempotent(conn: AsyncConnection) -> None:
    first = await ensure_partitions(conn, date(2028, 1, 1), 2)
    second = await ensure_partitions(conn, date(2028, 1, 1), 2)
    assert (
        first
        == second
        == ["price_history_2028_01", "price_history_2028_02", "price_history_2028_03"]
    )
    count = (
        await conn.execute(
            text("SELECT count(*) FROM pg_tables WHERE tablename LIKE 'price_history_2028_%'")
        )
    ).scalar_one()
    assert count == 3


async def test_discount_percent_range_enforced(conn: AsyncConnection) -> None:
    product_id = await insert_product(conn)
    with pytest.raises(IntegrityError, match="discount_percent_range"):
        async with conn.begin_nested():
            await conn.execute(
                text(
                    "INSERT INTO store_offers (store_product_id, region, currency, base_price, final_price, "
                    "discount_percent, is_free, observed_at, last_verified_at) "
                    "VALUES (:p, 'TR', 'TRY', 10, 5, 101, false, now(), now())"
                ),
                {"p": product_id},
            )


async def test_converted_price_requires_exchange_rate(conn: AsyncConnection) -> None:
    product_id = await insert_product(conn)
    with pytest.raises(IntegrityError, match="converted_price_has_rate"):
        async with conn.begin_nested():
            await conn.execute(
                text(
                    "INSERT INTO store_offers (store_product_id, region, currency, base_price, final_price, "
                    "discount_percent, is_free, price_try, observed_at, last_verified_at) "
                    "VALUES (:p, 'TR', 'USD', 10, 5, 50, false, 175.00, now(), now())"
                ),
                {"p": product_id},
            )


async def test_unknown_enum_value_rejected(conn: AsyncConnection) -> None:
    with pytest.raises(IntegrityError, match="product_type"):
        async with conn.begin_nested():
            await conn.execute(
                text(
                    "INSERT INTO store_products (store_id, external_id, title, normalized_title, product_type, store_url) "
                    "VALUES (1, 'x', 'x', 'x', 'movie', 'https://store.steampowered.com')"
                )
            )


async def test_overall_price_stats_unique_with_null_store(conn: AsyncConnection) -> None:
    game_id = (
        await conn.execute(
            text(
                "INSERT INTO games (slug, title, normalized_title) VALUES ('ornek', 'Örnek', 'ornek') RETURNING id"
            )
        )
    ).scalar_one()
    insert = text(
        "INSERT INTO game_price_stats (game_id, store_id, region, lowest_price, lowest_currency, lowest_at) "
        "VALUES (:g, NULL, 'TR', 1, 'TRY', now())"
    )
    await conn.execute(insert, {"g": game_id})
    with pytest.raises(IntegrityError):
        async with conn.begin_nested():
            await conn.execute(insert, {"g": game_id})


async def test_device_delete_cascades_to_favorites_and_alerts(conn: AsyncConnection) -> None:
    device_id = uuid.uuid4()
    game_id = (
        await conn.execute(
            text(
                "INSERT INTO games (slug, title, normalized_title) VALUES ('kaskad', 'Kaskad', 'kaskad') RETURNING id"
            )
        )
    ).scalar_one()
    await conn.execute(
        text("INSERT INTO devices (id, platform) VALUES (:d, 'android')"), {"d": device_id}
    )
    await conn.execute(
        text("INSERT INTO favorites (device_id, game_id) VALUES (:d, :g)"),
        {"d": device_id, "g": game_id},
    )
    await conn.execute(
        text(
            "INSERT INTO price_alerts (device_id, game_id, target_price_try) VALUES (:d, :g, 100)"
        ),
        {"d": device_id, "g": game_id},
    )
    with pytest.raises(IntegrityError):
        async with conn.begin_nested():
            await conn.execute(
                text("INSERT INTO favorites (device_id, game_id) VALUES (:d, :g)"),
                {"d": device_id, "g": game_id},
            )

    await conn.execute(text("DELETE FROM devices WHERE id = :d"), {"d": device_id})
    remaining = (
        await conn.execute(
            text(
                "SELECT (SELECT count(*) FROM favorites WHERE device_id = :d) + "
                "(SELECT count(*) FROM price_alerts WHERE device_id = :d)"
            ),
            {"d": device_id},
        )
    ).scalar_one()
    assert remaining == 0


async def test_price_history_rows_cannot_lose_their_product(conn: AsyncConnection) -> None:
    product_id = await insert_product(conn)
    await insert_history(conn, product_id, NOW)
    with pytest.raises(IntegrityError):
        async with conn.begin_nested():
            await conn.execute(text("DELETE FROM store_products WHERE id = :p"), {"p": product_id})
