import 'package:flutter/material.dart';

import '../../core/format.dart';
import '../../data/feed.dart';
import '../../widgets/common.dart';
import '../../widgets/tiles.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key, required this.onShowAllDeals, required this.onShowAllFree});

  final VoidCallback onShowAllDeals;
  final VoidCallback onShowAllFree;

  static const int topDealCount = 10;

  @override
  Widget build(BuildContext context) {
    return FeedView(
      builder: (context, feed, now) {
        final activeFree = feed.freeGamesAt(now, FreeStatus.active);
        final topDeals = feed.deals.take(topDealCount).toList();
        return [
          _SourceStatusBar(feed: feed, now: now),
          SectionTitle(
            'Şu an ücretsiz',
            trailing: TextButton(onPressed: onShowAllFree, child: const Text('Tümü')),
          ),
          if (activeFree.isEmpty)
            const EmptyMessage(icon: Icons.redeem_outlined, message: 'Şu an aktif ücretsiz kampanya yok.')
          else
            // Kart yüksekliği içeriğe göre belirlenir; sabit yükseklik dar ekranlarda taşar.
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 10),
              child: IntrinsicHeight(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (final game in activeFree)
                      FreeGameCard(game: game, source: feed.source(game.store), now: now, width: 260),
                  ],
                ),
              ),
            ),
          SectionTitle(
            'En yüksek indirimler',
            trailing: TextButton(onPressed: onShowAllDeals, child: const Text('Tümü')),
          ),
          if (topDeals.isEmpty)
            const EmptyMessage(icon: Icons.local_offer_outlined, message: 'Şu an listelenecek indirim yok.')
          else
            for (final deal in topDeals) DealTile(deal: deal, source: feed.source(deal.store), now: now),
        ];
      },
    );
  }
}

class _SourceStatusBar extends StatelessWidget {
  const _SourceStatusBar({required this.feed, required this.now});

  final Feed feed;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      child: Wrap(
        spacing: 8,
        runSpacing: 6,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          for (final store in StoreId.values)
            Builder(builder: (context) {
              final source = feed.source(store);
              final fresh = source?.isFresh(now) ?? false;
              final label = source?.fetchedAt == null
                  ? '${store.displayName}: veri yok'
                  : '${store.displayName} · ${formatAge(source!.fetchedAt!, now)}';
              return Chip(
                avatar: Icon(
                  fresh ? Icons.check_circle : Icons.error_outline,
                  size: 16,
                  color: fresh ? scheme.primary : scheme.error,
                ),
                label: Text(label),
                visualDensity: VisualDensity.compact,
              );
            }),
        ],
      ),
    );
  }
}
