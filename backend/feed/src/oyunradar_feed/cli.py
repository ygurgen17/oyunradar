"""Komut satırı: ``oyunradar-feed --out feed/v1.json [--previous eski.json] [--raw-dir ham/]``."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from oyunradar_feed.build import build_feed, run_source
from oyunradar_feed.http import create_client
from oyunradar_feed.models import FxRate, StoreCode
from oyunradar_feed.sources import epic, gog, gog_reviews, steam, steam_ratings, tcmb


def _load_previous(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _raw_recorder(raw_dir: Path) -> Any:
    raw_dir.mkdir(parents=True, exist_ok=True)
    counter = {"n": 0}

    def record(response: httpx.Response) -> None:
        response.read()
        counter["n"] += 1
        name = f"{counter['n']:02d}_{response.url.host}_{response.status_code}.txt"
        body = response.content
        if response.is_redirect:
            body = f"{response.request.url} -> {response.headers.get('location')}".encode()
        (raw_dir / name).write_bytes(body)

    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OyunRadar demo feed üretici")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--raw-dir", type=Path, help="Ham yanıtları hata ayıklama için kaydet")
    args = parser.parse_args(argv)

    now = datetime.now(UTC).replace(microsecond=0)
    client = create_client()
    if args.raw_dir:
        client.event_hooks["response"] = [_raw_recorder(args.raw_dir)]

    with client:
        fx: FxRate | None
        try:
            fx = tcmb.fetch(client)
        except Exception as exc:
            print(f"[uyarı] TCMB kuru alınamadı: {exc}", file=sys.stderr)
            fx = None

        outcomes = [
            run_source(StoreCode.STEAM, lambda: steam.fetch(client), now),
            run_source(StoreCode.EPIC, lambda: epic.fetch(client), now),
            run_source(StoreCode.GOG, lambda: gog.fetch(client), now),
        ]

        ids: dict[StoreCode, list[str]] = {store: [] for store in StoreCode}
        for outcome in outcomes:
            if outcome.result is not None:
                ids[outcome.store] += [d.external_id for d in outcome.result.deals]
                ids[outcome.store] += [g.external_id for g in outcome.result.free_games]
        ratings, rating_errors = steam_ratings.fetch(client, ids[StoreCode.STEAM])
        reviews, review_errors = gog_reviews.fetch(client, ids[StoreCode.GOG])
        for error in [*rating_errors, *review_errors]:
            print(f"[uyarı] puan/yorum: {error}", file=sys.stderr)

    feed = build_feed(
        outcomes, fx, now, _load_previous(args.previous), reviews=reviews, extra_ratings=ratings
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(feed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    for source in feed["sources"]:
        print(
            f"{source['store']:6} {source['status']:7} indirim={source['deal_count']:4} "
            f"ücretsiz={source['free_count']:3} {source['error'] or ''}"
        )
    print(f"kur: {feed['fx']}")
    print(f"puan: {len(feed['ratings'])}, yorumlu oyun: {len(feed['reviews'])}")
    # Hiçbir kaynak taze veri vermediyse iş başarısız sayılır (alarm için).
    return 0 if any(s["status"] == "ok" for s in feed["sources"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
