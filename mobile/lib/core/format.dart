import 'package:intl/intl.dart';

const String _locale = 'tr_TR';

/// Para birimine göre fiyat metni: ₺36,29 · $4,79
String formatPrice(String amount, String currency) {
  final value = double.tryParse(amount);
  if (value == null) return '—';
  if (value == 0) return 'Ücretsiz';
  final symbol = switch (currency) {
    'TRY' => '₺',
    'USD' => r'$',
    'EUR' => '€',
    _ => '$currency ',
  };
  return NumberFormat.currency(locale: _locale, symbol: symbol, decimalDigits: 2).format(value);
}

String formatTry(String amount) => formatPrice(amount, 'TRY');

/// Yalnızca TL gösterim. Kurla çevrilmiş fiyatların başında "≈" olur; TL karşılığı yoksa null.
String? tryText(String? amountTry, {required bool converted}) {
  if (amountTry == null) return null;
  final text = formatTry(amountTry);
  return converted && text != 'Ücretsiz' ? '≈ $text' : text;
}

/// 1.234.567
String formatCount(int value) => NumberFormat.decimalPattern(_locale).format(value);

/// 17 Aralık 19:00 (yerel saat)
String formatDateTime(DateTime value) => DateFormat('d MMMM HH:mm', 'tr').format(value.toLocal());

/// 14 Aralık 2025
String formatDate(DateTime value) => DateFormat('d MMMM y', 'tr').format(value.toLocal());

/// 14.12.2026
String formatIsoDate(String isoDate) {
  final parsed = DateTime.tryParse(isoDate);
  return parsed == null ? isoDate : DateFormat('dd.MM.yyyy', 'tr').format(parsed);
}

/// "az önce", "25 dk önce", "3 saat önce", "2 gün önce"
String formatAge(DateTime value, DateTime now) {
  final diff = now.difference(value);
  if (diff.inMinutes < 1) return 'az önce';
  if (diff.inMinutes < 60) return '${diff.inMinutes} dk önce';
  if (diff.inHours < 24) return '${diff.inHours} saat önce';
  return '${diff.inDays} gün önce';
}

/// Kampanya bitişine kalan süre: "2 gün kaldı", "5 saat kaldı"
String formatRemaining(DateTime end, DateTime now) {
  final diff = end.difference(now);
  if (diff.isNegative) return 'sona erdi';
  if (diff.inDays >= 1) return '${diff.inDays} gün kaldı';
  if (diff.inHours >= 1) return '${diff.inHours} saat kaldı';
  return '${diff.inMinutes.clamp(1, 59)} dk kaldı';
}

String bucketLabel(int bucket) => bucket >= 90 ? '%90+' : '%$bucket';
