import 'package:flutter/material.dart';

import '../core/format.dart';
import '../core/links.dart';
import '../data/feed.dart';
import '../features/detail/deal_detail_page.dart';
import 'common.dart';

class DealTile extends StatelessWidget {
  const DealTile({super.key, required this.deal, required this.source, required this.now});

  final Deal deal;
  final SourceInfo? source;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return InkWell(
      onTap: () => Navigator.of(context).push(
        MaterialPageRoute<void>(builder: (_) => DealDetailPage(deal: deal, source: source)),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(width: 120, child: GameImage(url: deal.image, radius: 8)),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(deal.title, maxLines: 2, overflow: TextOverflow.ellipsis, style: text.titleSmall),
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 6,
                    runSpacing: 4,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      StoreBadge(deal.store),
                      DiscountBadge(deal.discountPercent),
                    ],
                  ),
                  if (deal.endsAt != null) ...[
                    const SizedBox(height: 4),
                    Text(formatRemaining(deal.endsAt!, now), style: text.labelSmall),
                  ],
                  StaleNotice(source: source, now: now),
                ],
              ),
            ),
            const SizedBox(width: 8),
            PriceBlock(deal: deal),
          ],
        ),
      ),
    );
  }
}

class FreeGameCard extends StatelessWidget {
  const FreeGameCard({super.key, required this.game, required this.source, required this.now, this.width});

  final FreeGame game;
  final SourceInfo? source;
  final DateTime now;
  final double? width;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final upcoming = game.status == FreeStatus.upcoming;
    final String when;
    if (upcoming && game.startsAt != null) {
      when = 'Başlangıç: ${formatDateTime(game.startsAt!)}';
    } else if (game.endsAt != null) {
      when = 'Bitiş: ${formatDateTime(game.endsAt!)} · ${formatRemaining(game.endsAt!, now)}';
    } else {
      when = 'Bitiş tarihi mağazada belirtilmemiş';
    }

    return SizedBox(
      width: width,
      child: Card(
        clipBehavior: Clip.antiAlias,
        margin: const EdgeInsets.all(6),
        child: InkWell(
          onTap: () => openStoreLink(context, game.url),
          child: Padding(
            padding: const EdgeInsets.all(10),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                GameImage(url: game.image, aspectRatio: 16 / 9),
                const SizedBox(height: 8),
                Text(game.title, maxLines: 2, overflow: TextOverflow.ellipsis, style: text.titleSmall),
                const SizedBox(height: 6),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    StoreBadge(game.store),
                    Text(
                      upcoming ? 'Yakında ücretsiz' : 'Şu an ücretsiz',
                      style: text.labelMedium?.copyWith(
                        color: upcoming ? null : Theme.of(context).colorScheme.primary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Text(when, style: text.bodySmall, maxLines: 2, overflow: TextOverflow.ellipsis),
                StaleNotice(source: source, now: now),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
