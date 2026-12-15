# OyunRadar

Steam, Epic Games ve GOG'daki ücretsiz oyunları, indirimleri ve fiyat değişimlerini Türkiye bölgesi için tek yerde toplayan mobil uygulama.

Uygulama verisi ve APK: [oyunradar-data](https://github.com/ygurgen17/oyunradar-data) (açık). Bu depo gizli tutulabilir.

Mimari ve faz planı: [OyunRadar – Sistem Mimarisi ve Geliştirme Planı](https://claude.ai/artifact/1f9Einp7LmnHSeFtFLNFZF)

## Durum

| Faz | Kapsam | Durum |
| --- | --- | --- |
| 0 | Veri erişimi doğrulama ve izinler | Bekliyor |
| 1 | Altyapı ve veri modeli | **Tamamlandı** |
| 2 | Steam collector ve ingest pipeline | Sırada |
| 3 | GOG, Epic, oyun eşleştirme | — |
| 4 | Herkese açık API | — |
| 5 | Mobil MVP (Flutter) | — |
| 6 | Favoriler, alarmlar, bildirim (hesapsız) | — |
| 7 | Sertleştirme ve yayın | — |

## Temel ilkeler

- **Gerçek veri:** Sahte veya tahmini fiyat üretilmez. Verisi alınamayan mağaza için uygulama "Fiyat bulunamadı" gösterir.
- **Para birimi açıklığı:** Her fiyat kendi para birimiyle saklanır. Steam Türkiye fiyatları USD'dir; TL karşılığı TCMB kuruyla hesaplanır ve kurun tarihiyle birlikte gösterilir.
- **Tazelik:** Süresi içinde doğrulanmamış fiyat güncel gibi gösterilmez.
- **Geçmiş silinmez:** `price_history` append-only'dir ve aylık bölümlenir.
- **Demo sürüm hesapsızdır:** Kimlik, uygulamanın ürettiği anonim cihaz UUID'sidir.

## Depo yapısı

```
backend/
  core/                 oyunradar_core: config, DB modelleri, domain kuralları
    src/oyunradar_core/
      db/               base, session, models/, partitions
      domain/           money, discount, freshness, normalization
    tests/              birim testleri + integration/ (gerçek PostgreSQL)
  migrations/           Alembic
infra/                  docker-compose (PostgreSQL 16, Redis 7)
docs/                   mimari kararlar ve veri kaynakları
```

`backend/api`, `backend/collectors` ve `mobile/` ilgili fazlarda eklenecek.

## Geliştirme ortamı

Gereksinimler: Python 3.12+, [uv](https://docs.astral.sh/uv/), Docker.

```bash
# 1. Altyapıyı başlat
docker compose -f infra/docker-compose.yml up -d

# 2. Bağımlılıklar ve ortam
cd backend
uv sync
cp .env.example .env

# 3. Şemayı oluştur
set -a && source .env && set +a
uv run alembic upgrade head

# 4. Kontroller
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest          # OYUNRADAR_TEST_DATABASE_URL tanımlıysa entegrasyon testleri de çalışır
```

> Entegrasyon testleri `OYUNRADAR_TEST_DATABASE_URL` veritabanının `public` şemasını siler. Bu değişkeni asla ana veritabanına yönlendirmeyin.

## Veri modeli (özet)

| Alan | Tablolar |
| --- | --- |
| Katalog | `stores`, `games`, `store_products`, `match_candidates` |
| Fiyat | `store_offers` (güncel), `price_history` (append-only, aylık bölümlü), `free_promotions`, `game_price_stats`, `exchange_rates` |
| Demo kullanıcı | `devices`, `favorites`, `price_alerts`, `notifications` |
| Operasyon | `collector_runs`, `raw_snapshots` |

Kararların gerekçeleri: [docs/adr](docs/adr). Mağaza erişim koşulları: [docs/data-sources.md](docs/data-sources.md).
