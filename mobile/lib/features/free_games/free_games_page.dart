import 'package:flutter/material.dart';

import '../../data/feed.dart';
import '../../widgets/common.dart';
import '../../widgets/tiles.dart';

class FreeGamesPage extends StatelessWidget {
  const FreeGamesPage({super.key});

  @override
  Widget build(BuildContext context) {
    return FeedView(
      builder: (context, feed, now) {
        final active = feed.freeGamesAt(now, FreeStatus.active);
        final upcoming = feed.freeGamesAt(now, FreeStatus.upcoming);
        Widget card(FreeGame g) => Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10),
              child: FreeGameCard(game: g, source: feed.source(g.store), now: now),
            );
        return [
          const SectionTitle('Şu an ücretsiz'),
          if (active.isEmpty)
            const EmptyMessage(icon: Icons.redeem_outlined, message: 'Şu an aktif ücretsiz kampanya yok.')
          else
            ...active.map(card),
          const SectionTitle('Yakında ücretsiz'),
          if (upcoming.isEmpty)
            const EmptyMessage(icon: Icons.event_outlined, message: 'Duyurulmuş yeni kampanya yok.')
          else
            ...upcoming.map(card),
        ];
      },
    );
  }
}
