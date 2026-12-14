import 'package:flutter/material.dart';

import '../../core/format.dart';
import '../../core/links.dart';
import '../../data/feed.dart';
import '../../data/feed_controller.dart';
import '../../widgets/common.dart';

class DealDetailPage extends StatelessWidget {
  const DealDetailPage({super.key, required this.deal, required this.source});

  final Deal deal;
  final SourceInfo? source;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final scheme = Theme.of(context).colorScheme;
    final now = DateTime.now().toUtc();
    final fx = FeedScope.of(context).feed?.fx;
    final fetchedAt = source?.fetchedAt;

    return Scaffold(
      appBar: AppBar(title: Text(deal.store.displayName)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          GameImage(url: deal.image),
          const SizedBox(height: 16),
          Text(deal.title, style: text.headlineSmall),
          const SizedBox(height: 8),
          Row(children: [StoreBadge(deal.store), const SizedBox(width: 8), DiscountBadge(deal.discountPercent)]),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _row(context, 'Liste fiyatı', formatPrice(deal.basePrice, deal.currency), strike: true),
                  _row(context, 'İndirimli fiyat', formatPrice(deal.finalPrice, deal.currency), bold: true),
                  if (deal.priceTryIsConverted && deal.priceTry != null) ...[
                    _row(context, 'Yaklaşık TL', '≈ ${formatTry(deal.priceTry!)}'),
                    if (fx != null)
                      Padding(
                        padding: const EdgeInsets.only(top: 8),
                        child: Text(
                          '${deal.store.displayName} Türkiye fiyatlarını ${deal.currency} olarak verir. '
                          'TL karşılığı ${formatIsoDate(fx.rateDate)} tarihli TCMB döviz satış kuruyla '
                          'hesaplanmıştır; ödeyeceğiniz tutar bankanıza göre değişebilir.',
                          style: text.bodySmall?.copyWith(color: scheme.onSurfaceVariant),
                        ),
                      ),
                  ],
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
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: () => openStoreLink(context, deal.url),
            icon: const Icon(Icons.open_in_new),
            label: Text('${deal.store.displayName} sayfasına git'),
          ),
          const SizedBox(height: 8),
          Text(
            'Fiyatlar mağazadan alınır ve mağazada değişmiş olabilir. Satın almadan önce mağaza fiyatını kontrol edin.',
            style: text.bodySmall?.copyWith(color: scheme.onSurfaceVariant),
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
            style: text.bodyLarge?.copyWith(
              decoration: strike ? TextDecoration.lineThrough : null,
              fontWeight: bold ? FontWeight.w700 : null,
            ),
          ),
        ],
      ),
    );
  }
}
