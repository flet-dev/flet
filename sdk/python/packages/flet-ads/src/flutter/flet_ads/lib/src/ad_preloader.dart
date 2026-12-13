import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';
import '../utils/full_screen_ad_guard.dart';

class AdPreloaderService extends FletService {
  AdPreloaderService({required super.control});

  final Map<String, String> _started = {};
  bool _disposed = false;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
  }

  void _emit(String name, [dynamic data]) {
    if (!_disposed) control.triggerEvent(name, data);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    final String id = args['preload_id'];
    final String format = args['format'];
    switch (name) {
      case 'start':
        final configuration = PreloadConfiguration(
          adUnitId: args['unit_id'],
          bufferSize: args['buffer_size'],
          request: parseAdRequest(args['request'], const AdRequest())!,
        );
        final callback = PreloadCallback(
          onAdPreloaded: (id, _) => _emit('preloaded', {'preload_id': id}),
          onAdsExhausted: (id) => _emit('exhausted', {'preload_id': id}),
          onAdFailedToPreload: (id, error) =>
              _emit('error', {'preload_id': id, 'message': error.toString()}),
        );
        final start = switch (format) {
          'interstitial' => InterstitialAdPreloader.start,
          'rewarded' => RewardedAdPreloader.start,
          _ => AppOpenAdPreloader.start,
        };
        await start(
          preloadId: id,
          preloadConfiguration: configuration,
          callback: callback,
        );
        _started[id] = format;
      case 'count':
        return await switch (format) {
          'interstitial' => InterstitialAdPreloader.getNumAdsAvailable(id),
          'rewarded' => RewardedAdPreloader.getNumAdsAvailable(id),
          _ => AppOpenAdPreloader.getNumAdsAvailable(id),
        };
      case 'show':
        await _show(id, format);
      case 'destroy':
        await _destroy(id, format);
        _started.remove(id);
      default:
        throw Exception('Unknown AdPreloader method: $name');
    }
    return null;
  }

  Future<void> _destroy(String id, String format) => switch (format) {
    'interstitial' => InterstitialAdPreloader.destroy(id),
    'rewarded' => RewardedAdPreloader.destroy(id),
    _ => AppOpenAdPreloader.destroy(id),
  };

  Future<void> _show(String id, String format) async {
    if (!FullScreenAdGuard.tryClaim()) {
      throw StateError('Another full-screen ad is currently showing.');
    }
    try {
      switch (format) {
        case 'interstitial':
          final ad = await InterstitialAdPreloader.pollAd(id);
          if (ad == null) throw StateError('No preloaded ad is available.');
          prepareFullScreenAd(ad, control, () => _disposed);
          ad.fullScreenContentCallback = FullScreenContentCallback(
            onAdShowedFullScreenContent: (_) => _emit('open'),
            onAdFailedToShowFullScreenContent: (ad, error) {
              FullScreenAdGuard.release();
              _emit('error', error.toString());
              ad.dispose();
            },
            onAdDismissedFullScreenContent: (ad) {
              FullScreenAdGuard.release();
              _emit('close');
              ad.dispose();
            },
          );
          await ad.show();
        case 'rewarded':
          final ad = await RewardedAdPreloader.pollAd(id);
          if (ad == null) throw StateError('No preloaded ad is available.');
          prepareFullScreenAd(ad, control, () => _disposed);
          ad.fullScreenContentCallback = FullScreenContentCallback(
            onAdShowedFullScreenContent: (_) => _emit('open'),
            onAdFailedToShowFullScreenContent: (ad, error) {
              FullScreenAdGuard.release();
              _emit('error', error.toString());
              ad.dispose();
            },
            onAdDismissedFullScreenContent: (ad) {
              FullScreenAdGuard.release();
              _emit('close');
              ad.dispose();
            },
          );
          await ad.show(
            onUserEarnedReward: (_, reward) =>
                _emit('reward', {'type': reward.type, 'amount': reward.amount}),
          );
        default:
          final ad = await AppOpenAdPreloader.pollAd(id);
          if (ad == null) throw StateError('No preloaded ad is available.');
          prepareFullScreenAd(ad, control, () => _disposed);
          ad.fullScreenContentCallback = FullScreenContentCallback(
            onAdShowedFullScreenContent: (_) => _emit('open'),
            onAdFailedToShowFullScreenContent: (ad, error) {
              FullScreenAdGuard.release();
              _emit('error', error.toString());
              ad.dispose();
            },
            onAdDismissedFullScreenContent: (ad) {
              FullScreenAdGuard.release();
              _emit('close');
              ad.dispose();
            },
          );
          await ad.show();
      }
    } catch (_) {
      FullScreenAdGuard.release();
      rethrow;
    }
  }

  @override
  void dispose() {
    _disposed = true;
    control.removeInvokeMethodListener(_invokeMethod);
    _started.forEach((id, format) => _destroy(id, format));
    _started.clear();
    super.dispose();
  }
}
