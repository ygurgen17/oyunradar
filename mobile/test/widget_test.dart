import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:oyunradar/app.dart';
import 'package:oyunradar/data/feed.dart';
import 'package:oyunradar/data/feed_controller.dart';
import 'package:oyunradar/data/feed_repository.dart';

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

void main() {
  setUpAll(() => initializeDateFormatting('tr'));

  testWidgets('home shows free games and deals from feed', (tester) async {
    _usePhoneSize(tester);
    final controller = FeedController(_FakeSource(() async => Feed.fromJson(sampleFeedJson())));
    await tester.pumpWidget(OyunRadarApp(controller: controller));
    await tester.pumpAndSettle();

    expect(find.text('Test Ücretsiz Oyun'), findsWidgets);
    await tester.scrollUntilVisible(
      find.text('Test GOG Oyunu').first,
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Test GOG Oyunu'), findsWidgets);
    expect(find.text('Süresi Geçmiş'), findsNothing);
    expect(find.textContaining('GOG: veri yok'), findsOneWidget);
  });

  testWidgets('error state offers retry', (tester) async {
    final controller = FeedController(_FakeSource(() async => throw FeedLoadException('Bağlantı yok')));
    await tester.pumpWidget(OyunRadarApp(controller: controller));
    await tester.pumpAndSettle();

    expect(find.text('Bağlantı yok'), findsWidgets);
    expect(find.widgetWithText(FilledButton, 'Tekrar dene'), findsWidgets);
  });

  testWidgets('epic filter explains missing prices', (tester) async {
    _usePhoneSize(tester);
    final controller = FeedController(_FakeSource(() async => Feed.fromJson(sampleFeedJson())));
    await tester.pumpWidget(OyunRadarApp(controller: controller));
    await tester.pumpAndSettle();

    await tester.tap(find.text('İndirimler').last);
    await tester.pumpAndSettle();
    final epicChip = find.widgetWithText(ChoiceChip, 'Epic Games');
    await tester.ensureVisible(epicChip);
    await tester.pumpAndSettle();
    await tester.tap(epicChip);
    await tester.pumpAndSettle();

    expect(find.textContaining('Epic Games fiyat verisi bulunamadı'), findsOneWidget);
  });
}
