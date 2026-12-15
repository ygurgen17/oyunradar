import 'package:flutter/material.dart';

import '../../app_shell.dart';
import '../../core/format.dart';
import '../../core/theme.dart';
import '../../data/feed.dart';
import '../../widgets/common.dart';
import '../../widgets/tiles.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  static const int hotDealCount = 12;

  @override
  Widget build(BuildContext context) {
    final shell = ShellScope.of(context);
    return FeedView(
      builder: (context, feed, now) {
        final activeFree = feed.freeGamesAt(now, FreeStatus.active);
        // Sıcak fırsatlar: TL fiyatı bilinenler; puanı olanlar önce.
        final hot = feed.deals.where((d) => d.priceTry != null).toList()
          ..sort((a, b) {
            final ra = feed.ratings.containsKey(a.id) ? 0 : 1;
            final rb = feed.ratings.containsKey(b.id) ? 0 : 1;
            return ra != rb ? ra.compareTo(rb) : b.discountPercent.compareTo(a.discountPercent);
          });
        return [
          _Hero(onPressed: () => shell.openDeals()),
          _SourceStatusBar(feed: feed, now: now),
          const _SectionHeader('Kategoriler'),
          _Categories(shell: shell),
          _SectionHeader('Sıcak Fırsatlar', onMore: () => shell.openDeals()),
          if (hot.isEmpty)
            const EmptyMessage(icon: Icons.local_offer_outlined, message: 'Şu an listelenecek indirim yok.')
          else
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 10),
              child: IntrinsicHeight(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (final deal in hot.take(hotDealCount))
                      HotDealCard(deal: deal, source: feed.source(deal.store), rating: feed.ratings[deal.id]),
                  ],
                ),
              ),
            ),
          _SectionHeader('Şu an ücretsiz', onMore: () => shell.select(1)),
          if (activeFree.isEmpty)
            const EmptyMessage(icon: Icons.redeem_outlined, message: 'Şu an aktif ücretsiz kampanya yok.')
          else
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
          if (activeFree.isNotEmpty) _InfoBar('Şu an ${activeFree.length} oyun ücretsiz alınabiliyor.'),
        ];
      },
    );
  }
}

class _Hero extends StatelessWidget {
  const _Hero({required this.onPressed});

  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final p = AppColors.of(context);
    final text = Theme.of(context).textTheme;
    const white = Color(0xFFF2F5FF);
    return Container(
      margin: const EdgeInsets.fromLTRB(16, 8, 16, 4),
      padding: const EdgeInsets.fromLTRB(20, 22, 20, 20),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: p.primary.withValues(alpha: 0.45)),
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [p.heroStart, p.heroEnd],
        ),
        boxShadow: [BoxShadow(color: p.primary.withValues(alpha: 0.25), blurRadius: 24, spreadRadius: -6)],
      ),
      child: Stack(
        children: [
          Positioned(
            right: -10,
            top: -6,
            child: Icon(Icons.sports_esports, size: 120, color: p.secondary.withValues(alpha: 0.18)),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'GÜNÜN FIRSATLARI',
                style: text.labelMedium?.copyWith(color: p.secondary, letterSpacing: 1.5, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 8),
              Text.rich(
                TextSpan(
                  style: text.headlineMedium?.copyWith(color: white, fontWeight: FontWeight.w800, height: 1.1),
                  children: [
                    const TextSpan(text: 'Oyun dünyasını\n'),
                    TextSpan(
                      text: 'keşfet.',
                      style: TextStyle(color: p.brightness == Brightness.light ? white : p.primary),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 10),
              Text(
                'Ücretsiz oyunlar, kampanyalar ve fiyat düşüşleri tek yerde.',
                style: text.bodyMedium?.copyWith(color: white.withValues(alpha: 0.8)),
              ),
              const SizedBox(height: 16),
              OutlinedButton.icon(
                onPressed: onPressed,
                style: OutlinedButton.styleFrom(
                  foregroundColor: white,
                  side: BorderSide(color: p.primary, width: 1.5),
                  backgroundColor: p.primary.withValues(alpha: 0.15),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                ),
                icon: const Icon(Icons.chevron_right),
                label: const Text('Fırsatları Görüntüle'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _SectionHeader extends StatelessWidget {
  const _SectionHeader(this.title, {this.onMore});

  final String title;
  final VoidCallback? onMore;

  @override
  Widget build(BuildContext context) {
    final p = AppColors.of(context);
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 18, 8, 8),
      child: Row(
        children: [
          Container(
            width: 4,
            height: 20,
            decoration: BoxDecoration(color: p.primary, borderRadius: BorderRadius.circular(2)),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(title, style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700)),
          ),
          if (onMore != null)
            TextButton(
              onPressed: onMore,
              child: Row(mainAxisSize: MainAxisSize.min, children: [
                Text('Tümünü Gör', style: TextStyle(color: p.primary)),
                Icon(Icons.arrow_forward, size: 16, color: p.primary),
              ]),
            ),
        ],
      ),
    );
  }
}

class _Categories extends StatelessWidget {
  const _Categories({required this.shell});

  final ShellController shell;

  @override
  Widget build(BuildContext context) {
    final items = <(IconData, String, VoidCallback)>[
      (Icons.redeem_outlined, 'Ücretsiz\nOyunlar', () => shell.select(1)),
      (Icons.sell_outlined, 'İndirimler', () => shell.openDeals()),
      (Icons.local_fire_department_outlined, '%90+\nİndirim', () => shell.openDeals(const DealsFilter(bucket: 90))),
      (Icons.sports_esports_outlined, 'Steam\nFırsatları', () => shell.openDeals(const DealsFilter(store: StoreId.steam))),
      (Icons.album_outlined, 'GOG\nFırsatları', () => shell.openDeals(const DealsFilter(store: StoreId.gog))),
      (Icons.card_giftcard_outlined, 'Epic\nKampanyaları', () => shell.select(1)),
    ];
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12),
      child: GridView.count(
        crossAxisCount: 3,
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        childAspectRatio: 1.15,
        mainAxisSpacing: 8,
        crossAxisSpacing: 8,
        children: [for (final (icon, label, onTap) in items) _CategoryTile(icon: icon, label: label, onTap: onTap)],
      ),
    );
  }
}

class _CategoryTile extends StatelessWidget {
  const _CategoryTile({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final p = AppColors.of(context);
    final dark = p.brightness == Brightness.dark;
    return Material(
      color: p.tile,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: dark ? BorderSide(color: p.primary.withValues(alpha: 0.35)) : BorderSide.none,
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: onTap,
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, size: 28, color: dark ? p.primary : p.onTile),
            const SizedBox(height: 6),
            Text(
              label,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.labelMedium?.copyWith(color: p.onTile, height: 1.15),
            ),
          ],
        ),
      ),
    );
  }
}

class _InfoBar extends StatelessWidget {
  const _InfoBar(this.message);

  final String message;

  @override
  Widget build(BuildContext context) {
    final p = AppColors.of(context);
    return Container(
      margin: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: p.card,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: p.primary.withValues(alpha: 0.3)),
      ),
      child: Row(
        children: [
          Icon(Icons.info_outline, color: p.primary),
          const SizedBox(width: 10),
          Expanded(child: Text(message)),
        ],
      ),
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
      padding: const EdgeInsets.fromLTRB(16, 10, 16, 0),
      child: Wrap(
        spacing: 8,
        runSpacing: 6,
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
                label: Text(label, style: Theme.of(context).textTheme.labelSmall),
                visualDensity: VisualDensity.compact,
              );
            }),
        ],
      ),
    );
  }
}
