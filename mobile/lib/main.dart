import 'package:flutter/material.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'app.dart';
import 'core/theme.dart';
import 'data/feed_controller.dart';
import 'data/feed_repository.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await initializeDateFormatting('tr');
  final prefs = await SharedPreferences.getInstance();
  runApp(
    OyunRadarApp(
      controller: FeedController(HttpFeedSource()),
      themeController: ThemeController(prefs),
    ),
  );
}
