import 'package:flutter/material.dart';

import '../../core/format.dart';
import '../../core/links.dart';
import '../../data/feed.dart';
import '../../data/feed_controller.dart';
import '../../widgets/common.dart';
import '../../widgets/rating.dart';

class DealDetailPage extends StatelessWidget {
  const DealDetailPage({super.key, required this.deal, required this.source});

  final Deal deal;
  final SourceInfo? source;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final muted = Theme.of(context).colorScheme.onSurfaceVariant;
    final now = DateTime.now().toUtc();
    final feed = FeedScope.of(context).feed;
    final fx = feed?.fx;
    final rating = feed?.ratings[deal.id];
    final reviews = feed?.reviews[deal.id] ?? const <Review>[];
    final fetchedAt = source?.fetchedAt;
    final current = tryText(deal.priceTry, converted: deal.priceTryIsConverted);
    final base = tryText(deal.basePriceTry, converted: deal.priceTryIsConverted);

    return Scaffold(
      appBar: AppBar(title: Text(deal.store.displayName)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Stack(
            children: [
              GameImage(url: deal.image, radius: 14),
              Positioned(left: 10, bottom: 10, child: DiscountBadge(deal.discountPercent)),
            ],
          ),
          const SizedBox(height: 16),
          Text(deal.title, style: text.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          Row(children: [
            StoreBadge(deal.store),
            if (rating != null) ...[const SizedBox(width: 8), RatingBadge(rating)],
          ]),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (current == null)
                    Text('Fiyat bulunamadı', style: text.titleMedium)
                  else ...[
                    if (base != null) _row(context, 'Liste fiyatı', base, strike: true),
                    _row(context, 'İndirimli fiyat', current, bold: true),
                  ],
                  if (deal.priceTryIsConverted && fx != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Text(
                        '${deal.store.displayName} Türkiye\'de dolarla satış yapar. TL fiyat, '
                        '${formatIsoDate(fx.rateDate)} tarihli TCMB kuruyla hesaplanmıştır; '
                        'ödeyeceğiniz tutar bankanıza göre değişebilir.',
                        style: text.bodySmall?.copyWith(color: muted),
                      ),
                    ),
                  if (deal.endsAt != null)
                    _row(
                      context,
                      'İndirim bitişi',
                      '${formatDateTime(deal.endsAt!)} · ${formatRemaining(deal.endsAt!, now)}',
                    ),
                  if (fetchedAt != null) _row(context, 'Fiyat alındı', formatAge(fetchedAt, now)),
                  const SizedBox(height: 4),
                  StaleNotice(source: source, now: now),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: () => openStoreLink(context, deal.url),
            icon: const Icon(Icons.open_in_new),
            label: Text('${deal.store.displayName} sayfasına git'),
          ),
          const SectionTitle('Puan'),
          Card(child: Padding(padding: const EdgeInsets.all(12), child: RatingSection(rating: rating))),
          SectionTitle('Yorumlar', trailing: reviews.isEmpty ? null : Text('${reviews.length} yorum', style: text.labelMedium)),
          if (reviews.isEmpty)
            Text('Bu oyun için yorum bulunamadı.', style: text.bodyMedium?.copyWith(color: muted))
          else
            for (final review in reviews) ReviewCard(review: review),
          TextButton.icon(
            onPressed: () => openStoreLink(context, deal.url),
            icon: const Icon(Icons.forum_outlined),
            label: Text('Tüm yorumları ${deal.store.displayName}\'da gör'),
          ),
          Text(
            'Yorumlar ve puanlar mağazadan alınır. Fiyat mağazada değişmiş olabilir; satın almadan önce kontrol edin.',
            style: text.bodySmall?.copyWith(color: muted),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }

  Widget _row(BuildContext context, String label, String value, {bool strike = false, bool bold = false}) {
    final text = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Expanded(child: Text(label, style: text.bodyMedium)),
          Text(
            value,
            style: (bold ? text.titleLarge : text.bodyLarge)?.copyWith(
              decoration: strike ? TextDecoration.lineThrough : null,
              fontWeight: bold ? FontWeight.w800 : null,
            ),
          ),
        ],
      ),
    );
  }
}
