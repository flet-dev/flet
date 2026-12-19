import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ads.dart';
import '../utils/full_screen.dart';

/// Keeps full-screen ads of one ad unit loaded, with the SDK's preloaders.
class AdPreloaderService extends FletService {
  AdPreloaderService({required super.control});

  /// Makes the IDs of preloaders unique: the SDK keeps them in one registry.
  static int _lastId = 0;

  String? _configuration;
  String _preloadId = "";
  String? _format;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
    _start();
  }

  @override
  void update() {
    super.update();
    _start();
  }

  /// Starts a preloader for the current properties, replacing the previous one
  /// if they changed.
  void _start() {
    final format = control.getString("ad_format");
    final unitId = control.getString("unit_id")!;
    final bufferSize = control.getInt("buffer_size", 2)!;
    final request = control.get("request");
    final configuration = jsonEncode([format, unitId, bufferSize, request]);
    if (configuration == _configuration) return;

    _stop();
    _configuration = configuration;
    _format = format;
    final id = _preloadId = "flet-${++_lastId}";

    // The events of a replaced preloader are dropped.
    void trigger(String name, [dynamic data]) {
      if (id == _preloadId) control.triggerEvent(name, data);
    }

    final start = switch (format) {
      "rewarded" => RewardedAdPreloader.start,
      "appOpen" => AppOpenAdPreloader.start,
      _ => InterstitialAdPreloader.start,
    };
    start(
      preloadId: id,
      preloadConfiguration: PreloadConfiguration(
        adUnitId: unitId,
        request: parseAdRequest(request),
        bufferSize: bufferSize,
      ),
      callback: PreloadCallback(
        onAdPreloaded: (_, info) => trigger("load", loadEventData(info)),
        onAdsExhausted: (_) => trigger("exhausted"),
        onAdFailedToPreload: (_, error) =>
            trigger("error", errorEventData(error)),
      ),
    );
  }

  /// Stops the current preloader and discards its ads.
  void _stop() {
    if (_preloadId.isEmpty) return;
    final destroy = switch (_format) {
      "rewarded" => RewardedAdPreloader.destroy,
      "appOpen" => AppOpenAdPreloader.destroy,
      _ => InterstitialAdPreloader.destroy,
    };
    destroy(_preloadId);
    _preloadId = "";
  }

  Future<int> _getAvailableCount() => switch (_format) {
        "rewarded" => RewardedAdPreloader.getNumAdsAvailable(_preloadId),
        "appOpen" => AppOpenAdPreloader.getNumAdsAvailable(_preloadId),
        _ => InterstitialAdPreloader.getNumAdsAvailable(_preloadId),
      };

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "get_available_count":
        return _getAvailableCount();
      case "show":
        // A polled ad leaves the buffer, so take the slot first: another
        // show() can't take an ad then, which it couldn't show.
        reserveFullScreenAd();
        final preloadId = _preloadId;
        final AdWithoutView? ad;
        try {
          ad = await switch (_format) {
            "rewarded" => RewardedAdPreloader.pollAd(preloadId),
            "appOpen" => AppOpenAdPreloader.pollAd(preloadId),
            _ => InterstitialAdPreloader.pollAd(preloadId),
          };
        } catch (_) {
          releaseFullScreenAd();
          rethrow;
        }
        if (ad == null) {
          releaseFullScreenAd();
          throw StateError("No ad is loaded. Wait for on_load before show().");
        }
        // The service was disposed, or the preloader replaced, while the ad
        // was polled: its ad belongs to a preloader that no longer exists.
        if (preloadId != _preloadId) {
          releaseFullScreenAd();
          ad.dispose();
          throw StateError(
              "The preloader was stopped before its ad was shown.");
        }
        await showFullScreenAd(ad, control, reserved: true);
      default:
        throw Exception("Unknown AdPreloader method: $name");
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    _stop();
    super.dispose();
  }
}
