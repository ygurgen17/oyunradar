import 'dart:async';

import 'package:flutter/material.dart';

import 'app_shell.dart';
import 'core/theme.dart';
import 'data/feed_controller.dart';
import 'features/deals/deals_page.dart';
import 'features/free_games/free_games_page.dart';
import 'features/home/home_page.dart';
import 'features/settings/settings_page.dart';

class OyunRadarApp extends StatefulWidget {
  const OyunRadarApp({super.key, required this.controller, required this.themeController});

  final FeedController controller;
  final ThemeController themeController;

  @override
  State<OyunRadarApp> createState() => _OyunRadarAppState();
}

class _OyunRadarAppState extends State<OyunRadarApp> {
  final ShellController _shell = ShellController();

  @override
  void initState() {
    super.initState();
    unawaited(widget.controller.load());
  }

  @override
  void dispose() {
    _shell.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FeedScope(
      controller: widget.controller,
      child: ShellScope(
        controller: _shell,
        child: ListenableBuilder(
          listenable: widget.themeController,
          builder: (context, _) => MaterialApp(
            title: 'OyunRadar',
            debugShowCheckedModeBanner: false,
            locale: const Locale('tr', 'TR'),
            theme: buildTheme(widget.themeController.id),
            home: AppShell(themeController: widget.themeController),
          ),
        ),
      ),
    );
  }
}

class AppShell extends StatelessWidget {
  const AppShell({super.key, required this.themeController});

  final ThemeController themeController;

  static const _titles = ['OyunRadar', 'Ücretsiz Oyunlar', 'İndirimler'];

  @override
  Widget build(BuildContext context) {
    final shell = ShellScope.of(context);
    final index = shell.index;
    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            if (index == 0) ...[
              Icon(Icons.sports_esports, color: Theme.of(context).colorScheme.primary, size: 28),
              const SizedBox(width: 8),
            ],
            Text(_titles[index]),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Ayarlar',
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute<void>(builder: (_) => SettingsPage(themeController: themeController)),
            ),
          ),
        ],
      ),
      body: IndexedStack(
        index: index,
        children: const [HomePage(), FreeGamesPage(), DealsPage()],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: shell.select,
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Ana Sayfa'),
          NavigationDestination(icon: Icon(Icons.redeem_outlined), selectedIcon: Icon(Icons.redeem), label: 'Ücretsiz'),
          NavigationDestination(icon: Icon(Icons.sell_outlined), selectedIcon: Icon(Icons.sell), label: 'İndirimler'),
        ],
      ),
    );
  }
}
