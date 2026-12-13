import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';
import '../utils/full_screen_ad_guard.dart';

class RewardedInterstitialAdService extends FletService {
  RewardedInterstitialAdService({required super.control});

  static const _androidTestAdUnitId = 'ca-app-pub-3940256099942544/5354046379';
  static const _iosTestAdUnitId = 'ca-app-pub-3940256099942544/6978759866';

  RewardedInterstitialAd? _rewardedInterstitialAd;
  bool _disposed = false;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
    RewardedInterstitialAd.load(
      adUnitId: control.getString(
        'unit_id',
        isIOSMobile() ? _iosTestAdUnitId : _androidTestAdUnitId,
      )!,
      request: parseAdRequest(control.get('request'), const AdRequest())!,
      rewardedInterstitialAdLoadCallback: RewardedInterstitialAdLoadCallback(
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
          _rewardedInterstitialAd = ad;
          control.triggerEvent('load', responseInfoToMap(ad));
        },
        onAdFailedToLoad: (error) {
          if (!_disposed) control.triggerEvent('error', error.toString());
        },
      ),
    );
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case 'show':
        final ad = _rewardedInterstitialAd;
        if (ad == null) {
          throw StateError(
            'RewardedInterstitialAd is not loaded. Wait for on_load before calling show().',
          );
        }
        if (!FullScreenAdGuard.tryClaim()) {
          throw StateError('Another full-screen ad is currently showing.');
        }
        _rewardedInterstitialAd = null;
        try {
          final verification = parseServerSideVerification(
            control.get('server_side_verification'),
          );
          if (verification != null) {
            await ad.setServerSideOptions(verification);
          }
          await ad.show(
            onUserEarnedReward: (ad, reward) {
              if (_disposed) return;
              control.triggerEvent('reward', {
                'type': reward.type,
                'amount': reward.amount,
              });
            },
          );
        } catch (_) {
          FullScreenAdGuard.release();
          rethrow;
        }
        return null;
      default:
        throw Exception('Unknown RewardedInterstitialAd method: $name');
    }
  }

  @override
  void dispose() {
    _disposed = true;
    control.removeInvokeMethodListener(_invokeMethod);
    _rewardedInterstitialAd?.dispose();
    _rewardedInterstitialAd = null;
    super.dispose();
  }
}
