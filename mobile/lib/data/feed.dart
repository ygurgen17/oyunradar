/// Demo feed modeli (`schema_version` 1).
///
/// Feed, GitHub Actions'ta saatlik üretilir: mağazalardan gerçek veri,
/// TCMB kuru ve mağaza başına alınma zamanı içerir.
library;

const int supportedSchemaVersion = 1;

/// Fiyatın "güncel" kabul edildiği süre. Aşılırsa uygulama uyarı gösterir.
const Duration freshnessSla = Duration(hours: 6);

class FeedFormatException implements Exception {
  FeedFormatException(this.message);
  final String message;

  @override
  String toString() => 'FeedFormatException: $message';
}

enum StoreId {
  steam('Steam'),
  epic('Epic Games'),
  gog('GOG');

  const StoreId(this.displayName);
  final String displayName;

  static StoreId parse(Object? value) {
    for (final store in StoreId.values) {
      if (store.name == value) return store;
    }
    throw FeedFormatException('Bilinmeyen mağaza: $value');
  }
}

enum SourceStatus { ok, stale, failed }

enum FreeStatus { active, upcoming }

class FxInfo {
  const FxInfo({required this.currency, required this.tryRate, required this.rateDate, required this.source});

  final String currency;
  final String tryRate;
  final String rateDate;
  final String source;

  factory FxInfo.fromJson(Map<String, Object?> json) => FxInfo(
        currency: _string(json, 'currency'),
        tryRate: _string(json, 'try_rate'),
        rateDate: _string(json, 'rate_date'),
        source: _string(json, 'source'),
      );
}

class SourceInfo {
  const SourceInfo({required this.store, required this.status, required this.fetchedAt, required this.error});

  final StoreId store;
  final SourceStatus status;
  final DateTime? fetchedAt;
  final String? error;

  factory SourceInfo.fromJson(Map<String, Object?> json) => SourceInfo(
        store: StoreId.parse(json['store']),
        status: SourceStatus.values.firstWhere(
          (s) => s.name == json['status'],
          orElse: () => throw FeedFormatException('Geçersiz kaynak durumu: ${json['status']}'),
        ),
        fetchedAt: _dateOrNull(json['fetched_at']),
        error: json['error'] as String?,
      );

  /// Veri yoksa veya SLA'dan eskiyse güncel değildir.
  bool isFresh(DateTime now) {
    final fetched = fetchedAt;
    if (status == SourceStatus.failed || fetched == null) return false;
    return now.difference(fetched) <= freshnessSla;
  }
}

enum RatingSource { metacritic, gogUsers }

/// Puan 0–100 ölçeğindedir. Metacritic: eleştirmen puanı; GOG: kullanıcı puanı (5 üzerinden).
class Rating {
  const Rating({required this.source, required this.scorePercent, required this.reviewCount});

  final RatingSource? source;
  final int? scorePercent;
  final int? reviewCount;

  factory Rating.fromJson(Map<String, Object?> json) => Rating(
        source: switch (json['source']) {
          'metacritic' => RatingSource.metacritic,
          'gog_users' => RatingSource.gogUsers,
          _ => null,
        },
        scorePercent: json['score_percent'] as int?,
        reviewCount: json['review_count'] as int?,
      );
}

class Review {
  const Review({
    required this.title,
    required this.text,
    required this.stars,
    required this.language,
    required this.postedAt,
    required this.helpfulVotes,
  });

  final String? title;
  final String text;
  final int? stars;
  final String language;
  final DateTime? postedAt;
  final int helpfulVotes;

  factory Review.fromJson(Map<String, Object?> json) => Review(
        title: json['title'] as String?,
        text: _string(json, 'text'),
        stars: json['stars'] as int?,
        language: (json['language'] as String?) ?? '',
        postedAt: _dateOrNull(json['posted_at']),
        helpfulVotes: (json['helpful_votes'] as int?) ?? 0,
      );
}

class Deal {
  const Deal({
    required this.id,
    required this.store,
    required this.title,
    required this.url,
    required this.image,
    required this.currency,
    required this.basePrice,
    required this.finalPrice,
    required this.discountPercent,
    required this.bucket,
    required this.priceTry,
    required this.basePriceTry,
    required this.priceTryIsConverted,
    required this.endsAt,
  });

  final String id;
  final StoreId store;
  final String title;
  final String url;
  final String? image;
  final String currency;
  final String basePrice;
  final String finalPrice;
  final int discountPercent;
  final int? bucket;

  /// TL karşılığı. TRY fiyatlarda birebir; diğerlerinde TCMB kuruyla çevrilmiş.
  final String? priceTry;
  final String? basePriceTry;
  final bool priceTryIsConverted;
  final DateTime? endsAt;

  double? get priceTryValue => priceTry == null ? null : double.tryParse(priceTry!);

  factory Deal.fromJson(Map<String, Object?> json) => Deal(
        id: _string(json, 'id'),
        store: StoreId.parse(json['store']),
        title: _string(json, 'title'),
        url: _string(json, 'url'),
        image: json['image'] as String?,
        currency: _string(json, 'currency'),
        basePrice: _string(json, 'base_price'),
        finalPrice: _string(json, 'final_price'),
        discountPercent: _int(json, 'discount_percent'),
        bucket: json['bucket'] as int?,
        priceTry: json['price_try'] as String?,
        basePriceTry: json['base_price_try'] as String?,
        priceTryIsConverted: json['price_try_is_converted'] == true,
        endsAt: _dateOrNull(json['ends_at']),
      );
}

class FreeGame {
  const FreeGame({
    required this.id,
    required this.store,
    required this.title,
    required this.url,
    required this.image,
    required this.status,
    required this.startsAt,
    required this.endsAt,
  });

  final String id;
  final StoreId store;
  final String title;
  final String url;
  final String? image;
  final FreeStatus status;
  final DateTime? startsAt;
  final DateTime? endsAt;

  factory FreeGame.fromJson(Map<String, Object?> json) => FreeGame(
        id: _string(json, 'id'),
        store: StoreId.parse(json['store']),
        title: _string(json, 'title'),
        url: _string(json, 'url'),
        image: json['image'] as String?,
        status: json['status'] == 'upcoming' ? FreeStatus.upcoming : FreeStatus.active,
        startsAt: _dateOrNull(json['starts_at']),
        endsAt: _dateOrNull(json['ends_at']),
      );
}

class Feed {
  const Feed({
    required this.generatedAt,
    required this.fx,
    required this.sources,
    required this.freeGames,
    required this.deals,
    this.ratings = const {},
    this.reviews = const {},
  });

  final DateTime generatedAt;
  final FxInfo? fx;
  final List<SourceInfo> sources;
  final List<FreeGame> freeGames;
  final List<Deal> deals;

  /// Anahtar: ürün kimliği ("steam:123").
  final Map<String, Rating> ratings;
  final Map<String, List<Review>> reviews;

  factory Feed.fromJson(Map<String, Object?> json) {
    final version = json['schema_version'];
    if (version != supportedSchemaVersion) {
      throw FeedFormatException('Desteklenmeyen feed sürümü: $version');
    }
    final fx = json['fx'];
    return Feed(
      generatedAt: _date(json, 'generated_at'),
      fx: fx is Map<String, Object?> ? FxInfo.fromJson(fx) : null,
      sources: _list(json, 'sources').map(SourceInfo.fromJson).toList(growable: false),
      freeGames: _list(json, 'free_games').map(FreeGame.fromJson).toList(growable: false),
      deals: _list(json, 'deals').map(Deal.fromJson).toList(growable: false),
      ratings: {
        for (final e in _map(json, 'ratings').entries)
          if (e.value is Map<String, Object?>) e.key: Rating.fromJson(e.value! as Map<String, Object?>),
      },
      reviews: {
        for (final e in _map(json, 'reviews').entries)
          if (e.value is List)
            e.key: (e.value! as List).whereType<Map<String, Object?>>().map(Review.fromJson).toList(growable: false),
      },
    );
  }

  SourceInfo? source(StoreId store) {
    for (final s in sources) {
      if (s.store == store) return s;
    }
    return null;
  }

  /// Ücretsiz kampanyalar, süresi geçenler hariç (feed üretildikten sonra bitmiş olabilir).
  List<FreeGame> freeGamesAt(DateTime now, FreeStatus status) => freeGames
      .where((g) => g.status == status && (g.endsAt == null || g.endsAt!.isAfter(now)))
      .toList(growable: false);
}

String _string(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is String && value.isNotEmpty) return value;
  throw FeedFormatException('"$key" metin olmalı');
}

int _int(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is int) return value;
  throw FeedFormatException('"$key" tam sayı olmalı');
}

DateTime _date(Map<String, Object?> json, String key) {
  final parsed = _dateOrNull(json[key]);
  if (parsed == null) throw FeedFormatException('"$key" tarih olmalı');
  return parsed;
}

DateTime? _dateOrNull(Object? value) => value is String ? DateTime.tryParse(value)?.toUtc() : null;

/// Eski feed'lerde olmayabilir; yoksa boş döner.
Map<String, Object?> _map(Map<String, Object?> json, String key) {
  final value = json[key];
  return value is Map<String, Object?> ? value : const {};
}

List<Map<String, Object?>> _list(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! List) throw FeedFormatException('"$key" liste olmalı');
  return value.whereType<Map<String, Object?>>().toList(growable: false);
}
