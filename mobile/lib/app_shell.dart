import 'package:flutter/material.dart';

import 'data/feed.dart';

/// Sekmeler arası gezinme ve İndirimler sekmesine filtreyle gitme.
class ShellController extends ChangeNotifier {
  int _index = 0;
  DealsFilter? _pending;

  int get index => _index;

  void select(int index) {
    if (index == _index) return;
    _index = index;
    notifyListeners();
  }

  void openDeals([DealsFilter filter = const DealsFilter()]) {
    _pending = filter;
    _index = 2;
    notifyListeners();
  }

  /// İndirimler sekmesi bekleyen filtreyi bir kez alır.
  DealsFilter? takePendingFilter() {
    final pending = _pending;
    _pending = null;
    return pending;
  }
}

class DealsFilter {
  const DealsFilter({this.store, this.bucket});

  final StoreId? store;
  final int? bucket;
}

class ShellScope extends InheritedNotifier<ShellController> {
  const ShellScope({super.key, required ShellController controller, required super.child})
      : super(notifier: controller);

  static ShellController of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<ShellScope>()!.notifier!;
}
