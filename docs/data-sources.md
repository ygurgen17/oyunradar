# Veri kaynakları ve erişim koşulları

Son güncelleme: 15 Aralık 2026. Faz 0 sonunda her kaynak için karar ve izin yazışmaları bu dosyaya işlenecek.

| Kaynak | Kullanım | TR para birimi | Erişim | Durum |
| --- | --- | --- | --- | --- |
| Steam Web API (`IStoreService/GetAppList`) | Ürün listesi | — | Resmi, API anahtarı, günlük ~100.000 çağrı | Faz 0'da doğrulanacak |
| Steam mağaza ucu (`appdetails?cc=tr`) | Fiyat | USD (MENA-USD, 20.11.2023'ten beri) | Belgelenmemiş, IP başına ~200 istek / 5 dk | Valve'a yazılı teyit sorulacak |
| Epic `freeGamesPromotions?country=TR` | Ücretsiz kampanyalar | TRY | Herkese açık uç | Faz 0'da doğrulanacak |
| Epic fiyat verisi | Fiyat | TRY | Resmi API yok | Yasal kaynak yoksa uygulamada "Fiyat bulunamadı" |
| GOG katalog | Ürün, fiyat, ücretsiz | TRY (03.06.2026'dan beri) | Belgelenmemiş açık uç | Faz 0'da doğrulanacak |
| IsThereAnyDeal API | Yedek kaynak, eşleştirme, geçmiş | TR desteği doğrulanmadı | API anahtarı, 1000 istek / 5 dk, erişim iptal edilebilir | Karar bekliyor |
| TCMB `today.xml` | USD/TRY kuru | — | Resmi, herkese açık | Faz 2'de uygulanacak |

## Kurallar

- Bot korumasını aşmak için headless tarayıcı, proxy rotasyonu veya sahte User-Agent kullanılmaz.
- Her istek kendini `OyunRadarBot/<sürüm> (+iletişim)` olarak tanıtır.
- Hız sınırları mağaza başına token-bucket ile uygulanır; 429 yanıtında `Retry-After` beklenir.

## Kaynaklar

- [Steam Support — Türkiye ve Arjantin için USD fiyatlandırma](https://help.steampowered.com/faqs/view/2720-4EC7-B95A-1D2A)
- [Steam Web API Kullanım Koşulları](https://steamcommunity.com/dev/apiterms)
- [Epic Games Store — desteklenen para birimleri](https://www.epicgames.com/help/billing-and-payment-c-41804731/epic-games-store-c-39278613/will-there-be-an-exchange-rate-or-conversion-fee-when-i-purchase-from-the-epic-games-store-a15494521)
- [GOG — Türk lirası ve bölgesel fiyatlandırma](https://www.gog.com/pressroom/gog-welcomes-turkish-lira-and-regional-pricing-for-turkey/)
- [IsThereAnyDeal API belgeleri](https://docs.isthereanydeal.com/)
