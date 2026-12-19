import 'dart:async';
import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ads.dart';
import '../utils/full_screen.dart';

/// Loads and shows the full-screen ads of one ad unit, one at a time.
class FullScreenAdService extends FletService {
  FullScreenAdService({required super.control});

  AdWithoutView? _ad;
  DateTime? _loadedAt;
  String? _configuration;

  /// Identifies the current request, so that the result of an earlier one is
  /// dropped. Null when nothing is loading.
  Object? _request;

  /// How long Google considers a loaded ad valid.
  Duration get maxAge => const Duration(hours: 1);

  /// Whether the loaded ad can still be shown.
  @protected
  bool get isReady =>
      _ad != null && DateTime.now().difference(_loadedAt!) < maxAge;

  String _getConfiguration() =>
      jsonEncode([control.getString("unit_id"), control.get("request")]);

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
    load();
  }

  @override
  void update() {
    super.update();
    if (_getConfiguration() == _configuration) return;
    _discard();
    load();
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "load":
        load();
      case "show":
        await show();
      default:
        throw Exception("Unknown ${control.type} method: $name");
    }
  }

  /// Requests an ad, unless one is loading or ready.
  @protected
  void load() {
    if (_request != null || isReady) return;
    _discard();
    _configuration = _getConfiguration();
    final request = _request = Object();

    void onLoaded(AdWithoutView ad) {
      if (!identical(request, _request)) {
        ad.dispose();
        return;
      }
      _request = null;
      _ad = ad;
      _loadedAt = DateTime.now();
      control.triggerEvent("load", loadEventData(ad.responseInfo));
    }

    void onFailed(LoadAdError error) {
      if (!identical(request, _request)) return;
      _request = null;
      control.triggerEvent("error", errorEventData(error));
    }

    final unitId = control.getString("unit_id")!;
    final adRequest = control.get("request");
    switch (control.type) {
      case "InterstitialAd":
        InterstitialAd.load(
          adUnitId: unitId,
          request: parseAdRequest(adRequest),
          adLoadCallback: InterstitialAdLoadCallback(
            onAdLoaded: onLoaded,
            onAdFailedToLoad: onFailed,
          ),
        );
      case "AdManagerInterstitialAd":
        AdManagerInterstitialAd.load(
          adUnitId: unitId,
          request: parseAdManagerAdRequest(adRequest),
          adLoadCallback: AdManagerInterstitialAdLoadCallback(
            onAdLoaded: (ad) {
              ad.appEventListener = AppEventListener()
                ..onAppEvent = (_, name, info) => control.triggerEvent(
                      "app_event",
                      {"event_name": name, "info": info},
                    );
              onLoaded(ad);
            },
            onAdFailedToLoad: onFailed,
          ),
        );
      case "RewardedAd":
        RewardedAd.load(
          adUnitId: unitId,
          request: parseAdRequest(adRequest),
          rewardedAdLoadCallback: RewardedAdLoadCallback(
            onAdLoaded: onLoaded,
            onAdFailedToLoad: onFailed,
          ),
        );
      case "RewardedInterstitialAd":
        RewardedInterstitialAd.load(
          adUnitId: unitId,
          request: parseAdRequest(adRequest),
          rewardedInterstitialAdLoadCallback:
              RewardedInterstitialAdLoadCallback(
            onAdLoaded: onLoaded,
            onAdFailedToLoad: onFailed,
          ),
        );
      case "AppOpenAd":
        AppOpenAd.load(
          adUnitId: unitId,
          request: parseAdRequest(adRequest),
          adLoadCallback: AppOpenAdLoadCallback(
            onAdLoaded: onLoaded,
            onAdFailedToLoad: onFailed,
          ),
        );
    }
  }

  /// Shows the loaded ad. Throws a [StateError] if there is none.
  @protected
  Future<void> show() async {
    final ad = _ad;
    if (ad == null || !isReady) {
      throw StateError(
        ad == null
            ? "No ad is loaded. Wait for on_load before calling show()."
            : "The loaded ad has expired. Call load() and wait for on_load.",
      );
    }
    await showFullScreenAd(ad, control, onDone: onDone, onAccepted: () {
      _ad = null;
    });
  }

  /// Called when the ad that was shown is closed, or couldn't be shown.
  @protected
  void onDone() {}

  /// Drops the loaded ad, and the result of the current request.
  void _discard() {
    _request = null;
    _ad?.dispose();
    _ad = null;
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    _discard();
    super.dispose();
  }
}
