import 'package:flutter/material.dart';

import '../../app_shell.dart';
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
  String query = '',
  DealSort sort = DealSort.discount,
}) {
  final q = _fold(query.trim());
  final result = deals
      .where((d) =>
          (bucket == null || d.bucket == bucket) &&
          (store == null || d.store == store) &&
          (q.isEmpty || _fold(d.title).contains(q)))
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

/// Türkçe büyük/küçük harf duyarsız arama anahtarı.
String _fold(String value) => value
    .replaceAll('İ', 'i')
    .replaceAll('I', 'ı')
    .toLowerCase()
    .replaceAll('ı', 'i')
    .replaceAll('ş', 's')
    .replaceAll('ğ', 'g')
    .replaceAll('ü', 'u')
    .replaceAll('ö', 'o')
    .replaceAll('ç', 'c');

class DealsPage extends StatefulWidget {
  const DealsPage({super.key});

  @override
  State<DealsPage> createState() => _DealsPageState();
}

class _DealsPageState extends State<DealsPage> {
  static const List<int> buckets = [10, 20, 30, 40, 50, 60, 70, 80, 90];

  int? _bucket;
  StoreId? _store;
  String _query = '';
  DealSort _sort = DealSort.discount;
  final TextEditingController _search = TextEditingController();

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final pending = ShellScope.of(context).takePendingFilter();
    if (pending != null) {
      _bucket = pending.bucket;
      _store = pending.store;
    }
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FeedView(
      builder: (context, feed, now) {
        final deals = filterDeals(feed.deals, bucket: _bucket, store: _store, query: _query, sort: _sort);
        return [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
            child: TextField(
              controller: _search,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: 'Oyun ara...',
                prefixIcon: const Icon(Icons.search),
                contentPadding: const EdgeInsets.symmetric(vertical: 0),
                suffixIcon: _query.isEmpty
                    ? null
                    : IconButton(
                        icon: const Icon(Icons.close),
                        onPressed: () => setState(() {
                          _search.clear();
                          _query = '';
                        }),
                      ),
              ),
              onChanged: (v) => setState(() => _query = v),
            ),
          ),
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
                    DropdownMenuItem(value: DealSort.priceTry, child: Text('En düşük fiyat')),
                  ],
                  onChanged: (v) => setState(() => _sort = v ?? DealSort.discount),
                ),
              ],
            ),
          ),
          if (deals.isEmpty)
            EmptyMessage(icon: Icons.search_off, message: _emptyMessage())
          else
            for (final deal in deals)
              DealTile(deal: deal, source: feed.source(deal.store), now: now, rating: feed.ratings[deal.id]),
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
