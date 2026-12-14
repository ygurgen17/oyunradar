# ADR 0001 — Veri modelinin temel kararları

- Durum: Kabul edildi
- Tarih: 15 Aralık 2026

## Bağlam

Üç mağaza Türkiye'de farklı para birimleri ve erişim modelleriyle çalışıyor. Fiyat geçmişi silinmemeli, bayat veri güncel gösterilmemeli ve demo sürümde hesap sistemi olmayacak.

## Kararlar

1. **Kanonik oyun ile mağaza ürünü ayrıdır.** `games` kanonik oyunu, `store_products` mağazadaki kaydı tutar. Eşleştirme `store_products.game_id` ile yapılır. DLC, paket ve özel sürümler ana oyunla birleştirilmez (`product_type`).
2. **Para `NUMERIC(12,2)` + ISO 4217 kodudur.** Float kullanılmaz. TL karşılığı ayrı kolondur (`price_try`); para birimi TRY değilse hangi kurla çevrildiği (`fx_rate_id`) zorunludur. Bu kural veritabanında CHECK kısıtıyla da uygulanır.
3. **Güncel durum ve geçmiş ayrıdır.** `store_offers` ürün + bölge başına tek satırdır. `price_history` append-only'dir: fiyat değişince açık satırın `valid_to` alanı kapatılır, yeni satır eklenir. Ürün silinemez (`ON DELETE RESTRICT`), böylece geçmiş kaybolmaz.
4. **`price_history` aylık bölümlenir.** İlk migrasyon Aralık 2026'dan itibaren 13 ay ve bir `DEFAULT` bölüm oluşturur. Sonraki aylar bakım görevince önceden açılır (`ensure_partitions`). Varsayılan bölüme düşen satır sayısı izlenir.
5. **Sabit değer kümeleri VARCHAR + CHECK'tir.** Native ENUM yerine seçildi; yeni değer eklemek kilitlenmeden tek migrasyonla yapılır.
6. **Demo sürüm hesapsızdır.** `devices` tablosu tek kimliktir (istemcinin ürettiği UUID). `favorites`, `price_alerts`, `notifications` cihaza bağlıdır ve cihaz silinince kaskadla silinir. Hesap sistemi gelince `users` ve `devices.user_id` eklenecek.
7. **Tazelik mağaza seviyesinde iki katmanlıdır.** `stores.hot_sla_minutes` (sıcak set) ve `stores.long_tail_sla_minutes` (uzun kuyruk); ürünün katmanı `store_products.tracking_tier`'dır.

## Sonuçlar

- Bölümlü tabloda birincil anahtar `(id, valid_from)` olmak zorundadır; geçmiş satırına dışarıdan yabancı anahtar verilmez.
- Uygulama silinirse cihaz kimliği ve ona bağlı favori/alarmlar kaybolur; demo için kabul edildi.
