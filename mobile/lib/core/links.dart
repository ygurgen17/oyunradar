import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

/// Mağaza sayfasını harici tarayıcıda/uygulamada açar.
Future<void> openStoreLink(BuildContext context, String url) async {
  final uri = Uri.tryParse(url);
  final messenger = ScaffoldMessenger.of(context);
  final ok = uri != null && uri.scheme == 'https' && await launchUrl(uri, mode: LaunchMode.externalApplication);
  if (!ok) {
    messenger.showSnackBar(const SnackBar(content: Text('Mağaza sayfası açılamadı.')));
  }
}
