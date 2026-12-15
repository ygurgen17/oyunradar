import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'feed.dart';

/// Feed adresi derleme sırasında değiştirilebilir:
/// `flutter build apk --dart-define=FEED_URL=https://...`
const String defaultFeedUrl = String.fromEnvironment(
  'FEED_URL',
  defaultValue: 'https://raw.githubusercontent.com/ygurgen17/oyunradar-data/main/feed/v1.json',
);

class FeedLoadException implements Exception {
  FeedLoadException(this.userMessage, [this.cause]);

  /// Kullanıcıya gösterilecek Türkçe açıklama.
  final String userMessage;
  final Object? cause;

  @override
  String toString() => 'FeedLoadException: $userMessage ($cause)';
}

abstract interface class FeedSource {
  Future<Feed> load();
}

class HttpFeedSource implements FeedSource {
  HttpFeedSource({http.Client? client, Uri? uri})
      : _client = client ?? http.Client(),
        _uri = uri ?? Uri.parse(defaultFeedUrl);

  final http.Client _client;
  final Uri _uri;

  static const Duration timeout = Duration(seconds: 20);

  @override
  Future<Feed> load() async {
    final http.Response response;
    try {
      response = await _client.get(_uri, headers: const {'Accept': 'application/json'}).timeout(timeout);
    } on TimeoutException catch (e) {
      throw FeedLoadException('Sunucu zamanında yanıt vermedi. Bağlantınızı kontrol edin.', e);
    } catch (e) {
      throw FeedLoadException('Veriye ulaşılamadı. İnternet bağlantınızı kontrol edin.', e);
    }
    if (response.statusCode != 200) {
      throw FeedLoadException('Veri alınamadı (HTTP ${response.statusCode}).');
    }
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      if (decoded is! Map<String, Object?>) throw FeedFormatException('Kök nesne değil');
      return Feed.fromJson(decoded);
    } on FormatException catch (e) {
      throw FeedLoadException('Veri okunamadı.', e);
    } on FeedFormatException catch (e) {
      throw FeedLoadException('Veri biçimi beklenenden farklı. Uygulamayı güncelleyin.', e);
    }
  }
}
