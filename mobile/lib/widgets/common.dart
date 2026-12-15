import 'package:flutter/material.dart';

import '../core/format.dart';
import '../data/feed.dart';
import '../data/feed_controller.dart';

class GameImage extends StatelessWidget {
  const GameImage({super.key, required this.url, this.aspectRatio = 460 / 215, this.radius = 10});

  final String? url;
  final double aspectRatio;
  final double radius;

  @override
  Widget build(BuildContext context) {
    final placeholder = ColoredBox(
      color: Theme.of(context).colorScheme.surfaceContainerHighest,
      child: const Center(child: Icon(Icons.sports_esports_outlined)),
    );
    return ClipRRect(
      borderRadius: BorderRadius.circular(radius),
      child: AspectRatio(
        aspectRatio: aspectRatio,
        child: url == null
            ? placeholder
            : Image.network(
                url!,
                fit: BoxFit.cover,
                cacheWidth: 600,
                errorBuilder: (_, __, ___) => placeholder,
                loadingBuilder: (context, child, progress) => progress == null ? child : placeholder,
              ),
      ),
    );
  }
}

class StoreBadge extends StatelessWidget {
  const StoreBadge(this.store, {super.key});

  final StoreId store;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(
        color: scheme.secondaryContainer,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        store.displayName,
        style: Theme.of(context).textTheme.labelSmall?.copyWith(color: scheme.onSecondaryContainer),
      ),
    );
  }
}

class DiscountBadge extends StatelessWidget {
  const DiscountBadge(this.percent, {super.key});

  final int percent;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(color: scheme.primary, borderRadius: BorderRadius.circular(6)),
      child: Text(
        '-%$percent',
        style: Theme.of(context).textTheme.labelLarge?.copyWith(
              color: scheme.onPrimary,
              fontWeight: FontWeight.w700,
            ),
      ),
    );
  }
}

/// Yalnızca TL fiyat: eski fiyat üstü çizili, yeni fiyat. TL karşılığı yoksa "Fiyat bulunamadı".
class PriceBlock extends StatelessWidget {
  const PriceBlock({super.key, required this.deal, this.large = false, this.alignEnd = true});

  final Deal deal;
  final bool large;
  final bool alignEnd;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    final scheme = Theme.of(context).colorScheme;
    final current = tryText(deal.priceTry, converted: deal.priceTryIsConverted);
    if (current == null) {
      return Text('Fiyat bulunamadı', style: text.bodySmall?.copyWith(color: scheme.onSurfaceVariant));
    }
    final base = tryText(deal.basePriceTry, converted: deal.priceTryIsConverted);
    return Column(
      crossAxisAlignment: alignEnd ? CrossAxisAlignment.end : CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        if (base != null)
          Text(
            base,
            style: text.bodySmall?.copyWith(
              decoration: TextDecoration.lineThrough,
              color: scheme.onSurfaceVariant,
            ),
          ),
        Text(
          current,
          style: (large ? text.headlineSmall : text.titleMedium)?.copyWith(fontWeight: FontWeight.w800),
        ),
      ],
    );
  }
}

/// Kaynak verisi güncel değilse gösterilen uyarı satırı.
class StaleNotice extends StatelessWidget {
  const StaleNotice({super.key, required this.source, required this.now});

  final SourceInfo? source;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final s = source;
    if (s != null && s.isFresh(now)) return const SizedBox.shrink();
    final scheme = Theme.of(context).colorScheme;
    final message = s?.fetchedAt == null
        ? 'Veri alınamadı'
        : 'Güncel olmayabilir · ${formatAge(s!.fetchedAt!, now)} alındı';
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(Icons.schedule, size: 14, color: scheme.error),
        const SizedBox(width: 4),
        Flexible(
          child: Text(message, style: Theme.of(context).textTheme.labelSmall?.copyWith(color: scheme.error)),
        ),
      ],
    );
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.title, {super.key, this.trailing});

  final String title;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 20, 8, 8),
      child: Row(
        children: [
          Expanded(child: Text(title, style: Theme.of(context).textTheme.titleLarge)),
          if (trailing != null) trailing!,
        ],
      ),
    );
  }
}

class EmptyMessage extends StatelessWidget {
  const EmptyMessage({super.key, required this.icon, required this.message});

  final IconData icon;
  final String message;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(32),
      child: Column(
        children: [
          Icon(icon, size: 40, color: Theme.of(context).colorScheme.onSurfaceVariant),
          const SizedBox(height: 12),
          Text(message, textAlign: TextAlign.center),
        ],
      ),
    );
  }
}

/// Feed durumuna göre yükleniyor / hata / içerik gösterir; aşağı çekince yeniler.
class FeedView extends StatelessWidget {
  const FeedView({super.key, required this.builder});

  final List<Widget> Function(BuildContext context, Feed feed, DateTime now) builder;

  @override
  Widget build(BuildContext context) {
    final controller = FeedScope.of(context);
    final feed = controller.feed;
    final error = controller.error;

    if (feed == null) {
      if (error != null) {
        return Center(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.cloud_off_outlined, size: 48),
                const SizedBox(height: 12),
                Text(error.userMessage, textAlign: TextAlign.center),
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: controller.load,
                  icon: const Icon(Icons.refresh),
                  label: const Text('Tekrar dene'),
                ),
              ],
            ),
          ),
        );
      }
      return const Center(child: CircularProgressIndicator());
    }

    final now = DateTime.now().toUtc();
    return RefreshIndicator(
      onRefresh: controller.load,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.only(bottom: 24),
        children: [
          if (error != null)
            MaterialBanner(
              content: Text(error.userMessage),
              leading: const Icon(Icons.warning_amber_outlined),
              actions: [TextButton(onPressed: controller.load, child: const Text('Tekrar dene'))],
            ),
          ...builder(context, feed, now),
        ],
      ),
    );
  }
}
