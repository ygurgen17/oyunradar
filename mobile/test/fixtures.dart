/// Testler için feed yapısını temsil eden asgari girdi. Uygulamada gösterilen veri değildir.
Map<String, Object?> sampleFeedJson({DateTime? fetchedAt}) {
  final fetched = (fetchedAt ?? DateTime.now().toUtc()).toIso8601String();
  return {
    'schema_version': 1,
    'generated_at': fetched,
    'region': 'TR',
    'fx': {'currency': 'USD', 'try_rate': '50.0', 'rate_date': '2026-12-14', 'source': 'TCMB döviz satış'},
    'sources': [
      {'store': 'steam', 'status': 'ok', 'fetched_at': fetched, 'error': null},
      {'store': 'epic', 'status': 'ok', 'fetched_at': fetched, 'error': null},
      {'store': 'gog', 'status': 'failed', 'fetched_at': null, 'error': 'HTTP 503'},
    ],
    'free_games': [
      {
        'id': 'epic:a',
        'store': 'epic',
        'title': 'Test Ücretsiz Oyun',
        'url': 'https://store.epicgames.com/tr/p/test',
        'image': null,
        'status': 'active',
        'starts_at': '2026-12-01T16:00:00Z',
        'ends_at': '2099-12-31T16:00:00Z',
      },
      {
        'id': 'epic:b',
        'store': 'epic',
        'title': 'Süresi Geçmiş',
        'url': 'https://store.epicgames.com/tr/p/eski',
        'image': null,
        'status': 'active',
        'starts_at': null,
        'ends_at': '2020-01-01T00:00:00Z',
      },
    ],
    'deals': [
      {
        'id': 'steam:1',
        'store': 'steam',
        'title': 'Test Steam Oyunu',
        'url': 'https://store.steampowered.com/app/1/',
        'image': null,
        'currency': 'USD',
        'base_price': '10.00',
        'final_price': '2.50',
        'discount_percent': 75,
        'bucket': 70,
        'price_try': '125.00',
        'base_price_try': '500.00',
        'price_try_is_converted': true,
        'ends_at': null,
      },
      {
        'id': 'gog:2',
        'store': 'gog',
        'title': 'Test GOG Oyunu',
        'url': 'https://www.gog.com/en/game/test',
        'image': null,
        'currency': 'TRY',
        'base_price': '200.00',
        'final_price': '20.00',
        'discount_percent': 90,
        'bucket': 90,
        'price_try': '20.00',
        'base_price_try': '200.00',
        'price_try_is_converted': false,
        'ends_at': null,
      },
    ],
    'ratings': {
      'steam:1': {'source': 'metacritic', 'score_percent': 88, 'review_count': 1200},
      'gog:2': {'source': 'gog_users', 'score_percent': 86, 'review_count': 340},
    },
    'reviews': {
      'gog:2': [
        {
          'title': 'Test başlık',
          'text': 'Test yorum metni',
          'stars': 4,
          'language': 'tr-TR',
          'posted_at': '2026-01-02T10:00:00Z',
          'helpful_votes': 3,
        },
      ],
    },
  };
}
