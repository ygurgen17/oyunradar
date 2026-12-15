import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:oyunradar/core/format.dart';

void main() {
  setUpAll(() => initializeDateFormatting('tr'));

  test('formats prices with Turkish separators', () {
    expect(formatPrice('1234.50', 'TRY'), contains('1.234,50'));
    expect(formatPrice('1234.50', 'TRY'), contains('₺'));
    expect(formatPrice('4.79', 'USD'), contains(r'$'));
    expect(formatPrice('0.00', 'TRY'), 'Ücretsiz');
    expect(formatPrice('abc', 'TRY'), '—');
  });

  test('TL only text marks converted prices', () {
    expect(tryText('125.00', converted: true), startsWith('≈ '));
    expect(tryText('20.00', converted: false), isNot(startsWith('≈')));
    expect(tryText(null, converted: false), isNull);
    expect(tryText('0.00', converted: true), 'Ücretsiz');
  });

  test('bucket labels', () {
    expect(bucketLabel(10), '%10');
    expect(bucketLabel(90), '%90+');
  });

  test('relative times', () {
    final now = DateTime.utc(2026, 12, 15, 12);
    expect(formatAge(now.subtract(const Duration(minutes: 25)), now), '25 dk önce');
    expect(formatAge(now.subtract(const Duration(hours: 3)), now), '3 saat önce');
    expect(formatRemaining(now.add(const Duration(days: 2, hours: 1)), now), '2 gün kaldı');
    expect(formatRemaining(now.subtract(const Duration(minutes: 1)), now), 'sona erdi');
  });

  test('Turkish month names', () {
    expect(formatDateTime(DateTime(2026, 12, 17, 19)), '17 Aralık 19:00');
  });
}
