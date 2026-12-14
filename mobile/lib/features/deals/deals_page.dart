import 'package:flutter/material.dart';

import '../../core/format.dart';
import '../../data/feed.dart';
import '../../widgets/common.dart';
import '../../widgets/tiles.dart';

enum DealSort { discount, priceTry }

/// İndirim filtreleri; saf fonksiyon olarak test edilir.
List<Deal> filterDeals(
  List<Deal> deals, {
  int? bucket,
  StoreId? store,
  DealSort sort = DealSort.discount,
}) {
  final result = deals
      .where((d) => (bucket == null || d.bucket == bucket) && (store == null || d.store == store))
      .toList();
  if (sort == DealSort.priceTry) {
    // TL karşılığı olmayanlar en sona.
    result.sort((a, b) {
      final pa = a.priceTryValue;
      final pb = b.priceTryValue;
      if (pa == null && pb == null) return 0;
      if (pa == null) return 1;
      if (pb == null) return -1;
      return pa.compareTo(pb);
    });
  } else {
    result.sort((a, b) => b.discountPercent.compareTo(a.discountPercent));
  }
  return result;
}

class DealsPage extends StatefulWidget {
  const DealsPage({super.key});

  @override
  State<DealsPage> createState() => _DealsPageState();
}

class _DealsPageState extends State<DealsPage> {
  static const List<int> buckets = [10, 20, 30, 40, 50, 60, 70, 80, 90];

  int? _bucket;
  StoreId? _store;
  DealSort _sort = DealSort.discount;

  @override
  Widget build(BuildContext context) {
    return FeedView(
      builder: (context, feed, now) {
        final deals = filterDeals(feed.deals, bucket: _bucket, store: _store, sort: _sort);
        return [
          _chipRow([
            ChoiceChip(label: const Text('Tümü'), selected: _bucket == null, onSelected: (_) => setState(() => _bucket = null)),
            for (final b in buckets)
              ChoiceChip(
                label: Text(bucketLabel(b)),
                selected: _bucket == b,
                onSelected: (_) => setState(() => _bucket = b),
              ),
          ]),
          _chipRow([
            ChoiceChip(label: const Text('Tüm mağazalar'), selected: _store == null, onSelected: (_) => setState(() => _store = null)),
            for (final s in StoreId.values)
              ChoiceChip(label: Text(s.displayName), selected: _store == s, onSelected: (_) => setState(() => _store = s)),
          ]),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 4),
            child: Row(
              children: [
                Expanded(child: Text('${deals.length} indirim', style: Theme.of(context).textTheme.labelLarge)),
                DropdownButton<DealSort>(
                  value: _sort,
                  underline: const SizedBox.shrink(),
                  items: const [
                    DropdownMenuItem(value: DealSort.discount, child: Text('En yüksek indirim')),
                    DropdownMenuItem(value: DealSort.priceTry, child: Text('En düşük fiyat (TL)')),
                  ],
                  onChanged: (v) => setState(() => _sort = v ?? DealSort.discount),
                ),
              ],
            ),
          ),
          if (deals.isEmpty)
            EmptyMessage(icon: Icons.search_off, message: _emptyMessage())
          else
            for (final deal in deals) DealTile(deal: deal, source: feed.source(deal.store), now: now),
        ];
      },
    );
  }

  String _emptyMessage() {
    if (_store == StoreId.epic) {
      return 'Epic Games fiyat verisi bulunamadı. Epic, uygulamada yalnızca ücretsiz oyunlarla yer alır.';
    }
    return 'Bu filtreye uyan indirim yok.';
  }

  Widget _chipRow(List<Widget> chips) => SizedBox(
        height: 48,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
          itemCount: chips.length,
          separatorBuilder: (_, __) => const SizedBox(width: 6),
          itemBuilder: (_, i) => chips[i],
        ),
      );
}
