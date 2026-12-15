import 'package:flutter_test/flutter_test.dart';
import 'package:oyunradar/data/feed.dart';
import 'package:oyunradar/features/deals/deals_page.dart';

import 'fixtures.dart';

void main() {
  group('Feed.fromJson', () {
    test('parses sources, deals and free games', () {
      final feed = Feed.fromJson(sampleFeedJson());
      expect(feed.deals, hasLength(2));
      expect(feed.fx?.tryRate, '50.0');
      expect(feed.source(StoreId.gog)?.status, SourceStatus.failed);
      expect(feed.deals.first.priceTryIsConverted, isTrue);
      expect(feed.deals.first.basePriceTry, '500.00');
      expect(feed.ratings['steam:1']?.source, RatingSource.metacritic);
      expect(feed.ratings['gog:2']?.scorePercent, 86);
      expect(feed.reviews['gog:2']?.single.stars, 4);
    });

    test('older feeds without ratings and reviews still parse', () {
      final json = sampleFeedJson()
        ..remove('ratings')
        ..remove('reviews');
      final feed = Feed.fromJson(json);
      expect(feed.ratings, isEmpty);
      expect(feed.reviews, isEmpty);
    });

    test('rejects unsupported schema version', () {
      final json = sampleFeedJson()..['schema_version'] = 2;
      expect(() => Feed.fromJson(json), throwsA(isA<FeedFormatException>()));
    });

    test('rejects unknown store', () {
      final json = sampleFeedJson();
      (json['deals']! as List<Object?>).add({...(json['deals']! as List<Object?>).first! as Map<String, Object?>, 'store': 'xbox'});
      expect(() => Feed.fromJson(json), throwsA(isA<FeedFormatException>()));
    });

    test('expired free games are hidden', () {
      final feed = Feed.fromJson(sampleFeedJson());
      final active = feed.freeGamesAt(DateTime.now().toUtc(), FreeStatus.active);
      expect(active.map((g) => g.id), ['epic:a']);
    });
  });

  group('SourceInfo.isFresh', () {
    test('fresh within SLA, stale after, failed never', () {
      final now = DateTime.utc(2026, 12, 15, 12);
      final feed = Feed.fromJson(sampleFeedJson(fetchedAt: now.subtract(const Duration(hours: 5))));
      expect(feed.source(StoreId.steam)!.isFresh(now), isTrue);
      expect(feed.source(StoreId.steam)!.isFresh(now.add(const Duration(hours: 2))), isFalse);
      expect(feed.source(StoreId.gog)!.isFresh(now), isFalse);
    });
  });

  group('filterDeals', () {
    final deals = Feed.fromJson(sampleFeedJson()).deals;

    test('filters by bucket and store', () {
      expect(filterDeals(deals, bucket: 90).map((d) => d.id), ['gog:2']);
      expect(filterDeals(deals, store: StoreId.steam).map((d) => d.id), ['steam:1']);
      expect(filterDeals(deals, store: StoreId.epic), isEmpty);
    });

    test('searches titles ignoring Turkish case', () {
      expect(filterDeals(deals, query: 'STEAM').map((d) => d.id), ['steam:1']);
      expect(filterDeals(deals, query: 'gog oyunu').map((d) => d.id), ['gog:2']);
      expect(filterDeals(deals, query: 'yok'), isEmpty);
    });

    test('sorts by discount or TL price', () {
      expect(filterDeals(deals).map((d) => d.id), ['gog:2', 'steam:1']);
      expect(filterDeals(deals, sort: DealSort.priceTry).map((d) => d.id), ['gog:2', 'steam:1']);
    });
  });
}
