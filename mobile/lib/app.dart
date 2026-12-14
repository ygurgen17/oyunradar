import 'dart:async';

import 'package:flutter/material.dart';

import 'data/feed_controller.dart';
import 'features/deals/deals_page.dart';
import 'features/free_games/free_games_page.dart';
import 'features/home/home_page.dart';

class OyunRadarApp extends StatefulWidget {
  const OyunRadarApp({super.key, required this.controller});

  final FeedController controller;

  @override
  State<OyunRadarApp> createState() => _OyunRadarAppState();
}

class _OyunRadarAppState extends State<OyunRadarApp> {
  @override
  void initState() {
    super.initState();
    unawaited(widget.controller.load());
  }

  @override
  Widget build(BuildContext context) {
    const seed = Color(0xFF2E7D6B);
    return FeedScope(
      controller: widget.controller,
      child: MaterialApp(
        title: 'OyunRadar',
        debugShowCheckedModeBanner: false,
        locale: const Locale('tr', 'TR'),
        theme: ThemeData(colorSchemeSeed: seed, useMaterial3: true),
        darkTheme: ThemeData(colorSchemeSeed: seed, brightness: Brightness.dark, useMaterial3: true),
        home: const AppShell(),
      ),
    );
  }
}

class AppShell extends StatefulWidget {
  const AppShell({super.key});

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  int _index = 0;

  static const _titles = ['OyunRadar', 'Ücretsiz oyunlar', 'İndirimler'];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(_titles[_index])),
      body: IndexedStack(
        index: _index,
        children: [
          HomePage(
            onShowAllDeals: () => setState(() => _index = 2),
            onShowAllFree: () => setState(() => _index = 1),
          ),
          const FreeGamesPage(),
          const DealsPage(),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Ana sayfa'),
          NavigationDestination(icon: Icon(Icons.redeem_outlined), selectedIcon: Icon(Icons.redeem), label: 'Ücretsiz'),
          NavigationDestination(icon: Icon(Icons.local_offer_outlined), selectedIcon: Icon(Icons.local_offer), label: 'İndirimler'),
        ],
      ),
    );
  }
}
