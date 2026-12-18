import 'dart:async';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import 'full_screen_ad.dart';

/// A [FullScreenAdService] that always has the next ad loaded, and shows it when
/// the app returns from the background.
class AppOpenAdService extends FullScreenAdService {
  AppOpenAdService({required super.control});

  /// The services that follow the app state.
  ///
  /// The plugin's notifier is global, and every `appStateStream` is a new
  /// listener on one event channel, which replaces the previous one. So one
  /// subscription serves every service, and ends with the last one.
  static final Set<AppOpenAdService> _services = {};

  /// The subscription to the app state, shared by [_services].
  static StreamSubscription<AppState>? _appState;

  bool _inBackground = false;

  @override
  Duration get maxAge => const Duration(hours: 4);

  @override
  void init() {
    super.init();
    if (_services.isEmpty) {
      AppStateEventNotifier.startListening();
      _appState = AppStateEventNotifier.appStateStream.listen((state) {
        for (final service in _services.toList()) {
          service._onAppState(state);
        }
      });
    }
    _services.add(this);
  }

  /// Shows the ad, or loads one, when the app returns from the background.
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
    if (_services.contains(this)) load();
  }

  @override
  void dispose() {
    if (_services.remove(this) && _services.isEmpty) {
      _appState?.cancel();
      _appState = null;
      AppStateEventNotifier.stopListening();
    }
    super.dispose();
  }
}
