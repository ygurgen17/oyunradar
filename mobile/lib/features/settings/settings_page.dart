import 'package:flutter/material.dart';

import '../../core/theme.dart';

class SettingsPage extends StatelessWidget {
  const SettingsPage({super.key, required this.themeController});

  final ThemeController themeController;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Ayarlar')),
      body: ListenableBuilder(
        listenable: themeController,
        builder: (context, _) => ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text('Tema', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 12),
            GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 12,
              crossAxisSpacing: 12,
              childAspectRatio: 1.1,
              children: [
                for (final id in AppThemeId.values)
                  _ThemeOption(
                    id: id,
                    selected: themeController.id == id,
                    onTap: () => themeController.select(id),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _ThemeOption extends StatelessWidget {
  const _ThemeOption({required this.id, required this.selected, required this.onTap});

  final AppThemeId id;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final p = AppPalette.of(id);
    return InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: p.background,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: selected ? p.primary : p.muted.withValues(alpha: 0.3), width: selected ? 2.5 : 1),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Container(
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(10),
                  gradient: LinearGradient(colors: [p.heroStart, p.heroEnd]),
                  border: Border.all(color: p.primary.withValues(alpha: 0.6)),
                ),
                child: Center(child: Icon(Icons.sports_esports, color: p.secondary, size: 32)),
              ),
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                _dot(p.primary),
                _dot(p.secondary),
                _dot(p.card),
                const Spacer(),
                if (selected) Icon(Icons.check_circle, color: p.primary, size: 20),
              ],
            ),
            const SizedBox(height: 6),
            Text(id.label, style: TextStyle(color: p.onSurface, fontWeight: FontWeight.w600)),
          ],
        ),
      ),
    );
  }

  Widget _dot(Color color) => Container(
        width: 14,
        height: 14,
        margin: const EdgeInsets.only(right: 4),
        decoration: BoxDecoration(color: color, shape: BoxShape.circle, border: Border.all(color: Colors.white24)),
      );
}
