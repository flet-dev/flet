import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';
import '../utils/full_screen_ad_guard.dart';

class InterstitialAdService extends FletService {
  InterstitialAdService({required super.control});

  static const _androidTestAdUnitId = 'ca-app-pub-3940256099942544/1033173712';
  static const _iosTestAdUnitId = 'ca-app-pub-3940256099942544/4411468910';

  InterstitialAd? _interstitialAd;
  bool _disposed = false;

  @override
  void init() {
    super.init();
    debugPrint('InterstitialAd(${control.id}).init: ${control.properties}');
    control.addInvokeMethodListener(_invokeMethod);

    InterstitialAd.load(
      adUnitId: control.getString(
        'unit_id',
        isIOSMobile() ? _iosTestAdUnitId : _androidTestAdUnitId,
      )!,
      request: parseAdRequest(control.get('request'), const AdRequest())!,
      adLoadCallback: InterstitialAdLoadCallback(
        onAdLoaded: (ad) {
          if (_disposed) {
            ad.dispose();
            return;
          }
          prepareFullScreenAd(ad, control, () => _disposed);
          ad.fullScreenContentCallback = FullScreenContentCallback(
            onAdShowedFullScreenContent: (ad) {
              if (!_disposed) control.triggerEvent('open');
            },
            onAdImpression: (ad) {
              if (!_disposed) control.triggerEvent('impression');
            },
            onAdFailedToShowFullScreenContent: (ad, error) {
              FullScreenAdGuard.release();
              if (!_disposed) control.triggerEvent('error', error.toString());
              ad.dispose();
            },
            onAdDismissedFullScreenContent: (ad) {
              FullScreenAdGuard.release();
              if (!_disposed) control.triggerEvent('close');
              ad.dispose();
            },
            onAdClicked: (ad) {
              if (!_disposed) control.triggerEvent('click');
            },
          );
          _interstitialAd = ad;
          control.triggerEvent('load', responseInfoToMap(ad));
        },
        onAdFailedToLoad: (error) {
          if (!_disposed) control.triggerEvent('error', error.toString());
        },
      ),
    );
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    debugPrint('InterstitialAd.$name($args)');
    switch (name) {
      case 'show':
        final ad = _interstitialAd;
        if (ad == null) {
          throw StateError(
            'InterstitialAd is not loaded. Wait for on_load before calling show().',
          );
        }
        if (!FullScreenAdGuard.tryClaim()) {
          throw StateError('Another full-screen ad is currently showing.');
        }
        _interstitialAd = null;
        try {
          await ad.show();
        } catch (_) {
          FullScreenAdGuard.release();
          rethrow;
        }
        return null;
      default:
        throw Exception('Unknown InterstitialAd method: $name');
    }
  }

  @override
  void dispose() {
    debugPrint('InterstitialAd(${control.id}).dispose()');
    _disposed = true;
    control.removeInvokeMethodListener(_invokeMethod);
    _interstitialAd?.dispose();
    _interstitialAd = null;
    super.dispose();
  }
}
