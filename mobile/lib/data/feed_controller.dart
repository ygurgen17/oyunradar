import 'package:flutter/widgets.dart';

import 'feed.dart';
import 'feed_repository.dart';

/// Feed'i yükler ve ekranlara dağıtır. Yenileme sırasında eldeki veri korunur.
class FeedController extends ChangeNotifier {
  FeedController(this._source);

  final FeedSource _source;

  Feed? _feed;
  FeedLoadException? _error;
  bool _loading = false;

  Feed? get feed => _feed;
  FeedLoadException? get error => _error;
  bool get isLoading => _loading;

  Future<void> load() async {
    if (_loading) return;
    _loading = true;
    _error = null;
    notifyListeners();
    try {
      _feed = await _source.load();
    } on FeedLoadException catch (e) {
      _error = e;
    } catch (e) {
      _error = FeedLoadException('Beklenmeyen bir hata oluştu.', e);
    } finally {
      _loading = false;
      notifyListeners();
    }
  }
}

class FeedScope extends InheritedNotifier<FeedController> {
  const FeedScope({super.key, required FeedController controller, required super.child})
      : super(notifier: controller);

  static FeedController of(BuildContext context) {
    final scope = context.dependOnInheritedWidgetOfExactType<FeedScope>();
    assert(scope != null, 'FeedScope bulunamadı');
    return scope!.notifier!;
  }
}
