import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

enum AppThemeId {
  neonBlue('Neon Mavi'),
  crimson('Kızıl Ay'),
  neonDual('Neon Kırmızı-Mavi'),
  light('Açık');

  const AppThemeId(this.label);
  final String label;
}

/// Tema renkleri. Koyu temalarda arka plan ve kart tonları neon vurguyla eşleşir.
class AppPalette {
  const AppPalette({
    required this.brightness,
    required this.background,
    required this.surface,
    required this.card,
    required this.primary,
    required this.secondary,
    required this.onSurface,
    required this.muted,
    required this.heroStart,
    required this.heroEnd,
    required this.tile,
    required this.onTile,
  });

  final Brightness brightness;
  final Color background;
  final Color surface;
  final Color card;
  final Color primary;

  /// İkinci vurgu (Neon Kırmızı-Mavi temasında mavi).
  final Color secondary;
  final Color onSurface;
  final Color muted;
  final Color heroStart;
  final Color heroEnd;

  /// Kategori kutuları.
  final Color tile;
  final Color onTile;

  static AppPalette of(AppThemeId id) => switch (id) {
        AppThemeId.neonBlue => const AppPalette(
            brightness: Brightness.dark,
            background: Color(0xFF050A18),
            surface: Color(0xFF0A1229),
            card: Color(0xFF0D1733),
            primary: Color(0xFF3B82FF),
            secondary: Color(0xFF60A5FF),
            onSurface: Color(0xFFE6ECFF),
            muted: Color(0xFF8C9AC2),
            heroStart: Color(0xFF13245A),
            heroEnd: Color(0xFF050A18),
            tile: Color(0xFF0D1733),
            onTile: Color(0xFFE6ECFF),
          ),
        AppThemeId.crimson => const AppPalette(
            brightness: Brightness.dark,
            background: Color(0xFF0A0405),
            surface: Color(0xFF14080A),
            card: Color(0xFF1A0B0E),
            primary: Color(0xFFE5303A),
            secondary: Color(0xFFFF5A5F),
            onSurface: Color(0xFFF6E8E9),
            muted: Color(0xFFB08A8D),
            heroStart: Color(0xFF4A0D12),
            heroEnd: Color(0xFF0A0405),
            tile: Color(0xFF1A0B0E),
            onTile: Color(0xFFF6E8E9),
          ),
        AppThemeId.neonDual => const AppPalette(
            brightness: Brightness.dark,
            background: Color(0xFF07080F),
            surface: Color(0xFF0E1019),
            card: Color(0xFF12141F),
            primary: Color(0xFFE8323F),
            secondary: Color(0xFF2F6BFF),
            onSurface: Color(0xFFECEEF5),
            muted: Color(0xFF9097AD),
            heroStart: Color(0xFF3A0E1A),
            heroEnd: Color(0xFF0B1638),
            tile: Color(0xFF12141F),
            onTile: Color(0xFFECEEF5),
          ),
        AppThemeId.light => const AppPalette(
            brightness: Brightness.light,
            background: Color(0xFFEEF2FA),
            surface: Color(0xFFFFFFFF),
            card: Color(0xFFFFFFFF),
            primary: Color(0xFF2E4A86),
            secondary: Color(0xFF4F6FB3),
            onSurface: Color(0xFF15203A),
            muted: Color(0xFF5C6784),
            heroStart: Color(0xFF26355C),
            heroEnd: Color(0xFF0F1830),
            tile: Color(0xFF2B3A5E),
            onTile: Color(0xFFFFFFFF),
          ),
      };
}

/// Tema ekranları tarafından okunur: `AppColors.of(context)`.
class AppColors extends ThemeExtension<AppColors> {
  const AppColors(this.palette);

  final AppPalette palette;

  static AppPalette of(BuildContext context) => Theme.of(context).extension<AppColors>()!.palette;

  @override
  AppColors copyWith({AppPalette? palette}) => AppColors(palette ?? this.palette);

  @override
  AppColors lerp(covariant AppColors? other, double t) => t < 0.5 ? this : (other ?? this);
}

ThemeData buildTheme(AppThemeId id) {
  final p = AppPalette.of(id);
  final scheme = ColorScheme.fromSeed(
    seedColor: p.primary,
    brightness: p.brightness,
  ).copyWith(
    primary: p.primary,
    secondary: p.secondary,
    surface: p.surface,
    onSurface: p.onSurface,
    onSurfaceVariant: p.muted,
    surfaceContainerHighest: p.card,
  );
  final border = BorderSide(color: p.primary.withValues(alpha: p.brightness == Brightness.dark ? 0.28 : 0.12));
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: p.background,
    extensions: [AppColors(p)],
    appBarTheme: AppBarTheme(
      backgroundColor: p.background,
      foregroundColor: p.onSurface,
      elevation: 0,
      scrolledUnderElevation: 0,
      titleTextStyle: TextStyle(color: p.onSurface, fontSize: 20, fontWeight: FontWeight.w700),
    ),
    cardTheme: CardThemeData(
      color: p.card,
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: border),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: p.surface,
      indicatorColor: p.primary.withValues(alpha: 0.22),
      iconTheme: WidgetStateProperty.resolveWith(
        (states) => IconThemeData(color: states.contains(WidgetState.selected) ? p.primary : p.muted),
      ),
      labelTextStyle: WidgetStateProperty.resolveWith(
        (states) => TextStyle(
          fontSize: 12,
          color: states.contains(WidgetState.selected) ? p.primary : p.muted,
          fontWeight: states.contains(WidgetState.selected) ? FontWeight.w600 : FontWeight.w400,
        ),
      ),
    ),
    chipTheme: ChipThemeData(
      backgroundColor: p.card,
      selectedColor: p.primary.withValues(alpha: 0.25),
      side: border,
      labelStyle: TextStyle(color: p.onSurface),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: p.card,
      hintStyle: TextStyle(color: p.muted),
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(28), borderSide: border),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(28), borderSide: border),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(28),
        borderSide: BorderSide(color: p.primary),
      ),
    ),
  );
}

/// Seçili temayı tutar ve cihazda saklar.
class ThemeController extends ChangeNotifier {
  ThemeController(this._prefs) : _id = _read(_prefs);

  static const String _key = 'theme';

  final SharedPreferences _prefs;
  AppThemeId _id;

  AppThemeId get id => _id;

  static AppThemeId _read(SharedPreferences prefs) {
    final stored = prefs.getString(_key);
    return AppThemeId.values.firstWhere((t) => t.name == stored, orElse: () => AppThemeId.neonBlue);
  }

  Future<void> select(AppThemeId id) async {
    if (id == _id) return;
    _id = id;
    notifyListeners();
    await _prefs.setString(_key, id.name);
  }
}
