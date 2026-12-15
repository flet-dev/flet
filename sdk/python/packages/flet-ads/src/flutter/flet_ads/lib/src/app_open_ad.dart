import 'dart:async';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import 'full_screen_ad.dart';

/// A [FullScreenAdService] that always has the next ad loaded, and shows it when
/// the app returns from the background.
class AppOpenAdService extends FullScreenAdService {
  AppOpenAdService({required super.control});

  /// The number of services that need the app state. The plugin's notifier is
  /// global, so it is stopped only when the last one is gone.
  static int _listeners = 0;

  StreamSubscription<AppState>? _appState;
  bool _inBackground = false;

  @override
  Duration get maxAge => const Duration(hours: 4);

  @override
  void init() {
    super.init();
    if (_listeners++ == 0) AppStateEventNotifier.startListening();
    _appState = AppStateEventNotifier.appStateStream.listen(_onAppState);
  }

  Future<void> _onAppState(AppState state) async {
    if (state == AppState.background) {
      _inBackground = true;
      return;
    }
    // The first state reported while the app starts is `foreground` too.
    if (!_inBackground) return;
    _inBackground = false;
    if (!control.getBool("show_on_foreground", true)!) return;
    if (!isReady) return load();
    try {
      await show();
    } catch (error) {
      debugPrint("AppOpenAd(${control.id}) not shown: $error");
    }
  }

  @override
  void onDone() {
    if (_appState != null) load();
  }

  @override
  void dispose() {
    _appState?.cancel();
    _appState = null;
    if (--_listeners == 0) AppStateEventNotifier.stopListening();
    super.dispose();
  }
}
