import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:oyunradar/app.dart';
import 'package:oyunradar/core/theme.dart';
import 'package:oyunradar/data/feed.dart';
import 'package:oyunradar/data/feed_controller.dart';
import 'package:oyunradar/data/feed_repository.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fixtures.dart';

class _FakeSource implements FeedSource {
  _FakeSource(this._result);

  final Future<Feed> Function() _result;

  @override
  Future<Feed> load() => _result();
}

/// Gerçek telefon boyutu (1080x2400, 2.75 dpr ≈ 393x873 mantıksal piksel).
void _usePhoneSize(WidgetTester tester) {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 2.75;
  addTearDown(tester.view.reset);
}

Future<ThemeController> _pumpApp(WidgetTester tester, Future<Feed> Function() load) async {
  _usePhoneSize(tester);
  SharedPreferences.setMockInitialValues({});
  final themeController = ThemeController(await SharedPreferences.getInstance());
  await tester.pumpWidget(
    OyunRadarApp(controller: FeedController(_FakeSource(load)), themeController: themeController),
  );
  await tester.pumpAndSettle();
  return themeController;
}

Future<Feed> _sampleFeed() async => Feed.fromJson(sampleFeedJson());

Future<void> _scrollTo(WidgetTester tester, Finder finder) => tester.scrollUntilVisible(
      finder,
      300,
      scrollable: find.byType(Scrollable).first,
    );

void main() {
  setUpAll(() => initializeDateFormatting('tr'));

  testWidgets('home shows hero, hot deals in TL and free games', (tester) async {
    await _pumpApp(tester, _sampleFeed);

    expect(find.text('Fırsatları Görüntüle'), findsOneWidget);
    await _scrollTo(tester, find.text('Test GOG Oyunu').first);
    expect(find.textContaining(r'$'), findsNothing);
    await _scrollTo(tester, find.text('Test Ücretsiz Oyun').first);
    expect(find.text('Süresi Geçmiş'), findsNothing);
  });

  testWidgets('error state offers retry', (tester) async {
    await _pumpApp(tester, () async => throw FeedLoadException('Bağlantı yok'));

    expect(find.text('Bağlantı yok'), findsWidgets);
    expect(find.widgetWithText(FilledButton, 'Tekrar dene'), findsWidgets);
  });

  testWidgets('epic filter explains missing prices', (tester) async {
    await _pumpApp(tester, _sampleFeed);

    await tester.tap(find.text('İndirimler').last);
    await tester.pumpAndSettle();
    final epicChip = find.widgetWithText(ChoiceChip, 'Epic Games');
    await tester.ensureVisible(epicChip);
    await tester.pumpAndSettle();
    await tester.tap(epicChip);
    await tester.pumpAndSettle();

    expect(find.textContaining('Epic Games fiyat verisi bulunamadı'), findsOneWidget);
  });

  testWidgets('detail shows rating and reviews', (tester) async {
    await _pumpApp(tester, _sampleFeed);

    await _scrollTo(tester, find.text('Test GOG Oyunu').first);
    await tester.tap(find.text('Test GOG Oyunu').first);
    await tester.pumpAndSettle();

    expect(find.text('GOG kullanıcı puanı'), findsOneWidget);
    await _scrollTo(tester, find.text('Test yorum metni'));
    expect(find.text('Test başlık'), findsOneWidget);
  });

  testWidgets('theme can be changed from settings and is saved', (tester) async {
    final themeController = await _pumpApp(tester, _sampleFeed);

    await tester.tap(find.byTooltip('Ayarlar'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Kızıl Ay'));
    await tester.pumpAndSettle();

    expect(themeController.id, AppThemeId.crimson);
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getString('theme'), 'crimson');
  });
}
