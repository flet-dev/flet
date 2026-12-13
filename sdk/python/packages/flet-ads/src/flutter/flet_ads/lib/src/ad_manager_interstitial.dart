import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';
import '../utils/full_screen_ad_guard.dart';

class AdManagerInterstitialAdService extends FletService {
  AdManagerInterstitialAdService({required super.control});

  AdManagerInterstitialAd? _ad;
  bool _disposed = false;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
    AdManagerInterstitialAd.load(
      adUnitId: control.getString('unit_id')!,
      request: parseAdManagerAdRequest(control.get('request')),
      adLoadCallback: AdManagerInterstitialAdLoadCallback(
        onAdLoaded: (ad) {
          if (_disposed) {
            ad.dispose();
            return;
          }
          prepareFullScreenAd(ad, control, () => _disposed);
          ad.appEventListener = AppEventListener()
            ..onAppEvent = (ad, name, data) {
              if (!_disposed) {
                control.triggerEvent('app_event', {'name': name, 'info': data});
              }
            };
          ad.fullScreenContentCallback = FullScreenContentCallback(
            onAdShowedFullScreenContent: (ad) {
              if (!_disposed) control.triggerEvent('open');
            },
            onAdImpression: (ad) {
              if (!_disposed) control.triggerEvent('impression');
            },
            onAdClicked: (ad) {
              if (!_disposed) control.triggerEvent('click');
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
          );
          _ad = ad;
          control.triggerEvent('load', responseInfoToMap(ad));
        },
        onAdFailedToLoad: (error) {
          if (!_disposed) control.triggerEvent('error', error.toString());
        },
      ),
    );
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    if (name != 'show') {
      throw Exception('Unknown AdManagerInterstitialAd method: $name');
    }
    final ad = _ad;
    if (ad == null) throw StateError('AdManagerInterstitialAd is not loaded.');
    if (!FullScreenAdGuard.tryClaim()) {
      throw StateError('Another full-screen ad is currently showing.');
    }
    _ad = null;
    try {
      await ad.show();
    } catch (_) {
      FullScreenAdGuard.release();
      rethrow;
    }
    return null;
  }

  @override
  void dispose() {
    _disposed = true;
    control.removeInvokeMethodListener(_invokeMethod);
    _ad?.dispose();
    _ad = null;
    super.dispose();
  }
}
