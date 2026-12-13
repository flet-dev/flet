import 'dart:async';

import 'package:flet/flet.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';
import '../utils/full_screen_ad_guard.dart';

class AppOpenAdService extends FletService {
  AppOpenAdService({required super.control});

  static const _androidTestAdUnitId = 'ca-app-pub-3940256099942544/9257395921';
  static const _iosTestAdUnitId = 'ca-app-pub-3940256099942544/5575463023';
  static const _maxCacheAge = Duration(hours: 4);

  AppOpenAd? _appOpenAd;
  DateTime? _loadedAt;
  StreamSubscription<AppState>? _appStateSubscription;
  bool _disposed = false;
  bool _showing = false;
  bool _wasBackgrounded = false;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
    _loadAd();
    _startListening();
  }

  Future<void> _startListening() async {
    try {
      await AppStateEventNotifier.startListening();
      if (_disposed) {
        await AppStateEventNotifier.stopListening();
        return;
      }
      _appStateSubscription = AppStateEventNotifier.appStateStream.listen(
        (state) {
          if (_disposed) return;
          if (state == AppState.background) {
            _wasBackgrounded = true;
          } else {
            control.triggerEvent('foreground');
            if (_wasBackgrounded &&
                (control.getBool('show_on_foreground') ?? true)) {
              _wasBackgrounded = false;
              _showIfFresh();
            }
          }
        },
        onError: (Object error) {
          if (!_disposed) control.triggerEvent('error', error.toString());
        },
      );
    } catch (error) {
      if (!_disposed) control.triggerEvent('error', error.toString());
    }
  }

  void _loadAd() {
    if (_disposed) return;
    AppOpenAd.load(
      adUnitId: control.getString(
        'unit_id',
        isIOSMobile() ? _iosTestAdUnitId : _androidTestAdUnitId,
      )!,
      request: parseAdRequest(control.get('request'), const AdRequest())!,
      adLoadCallback: AppOpenAdLoadCallback(
        onAdLoaded: (ad) {
          if (_disposed) {
            ad.dispose();
            return;
          }
          _appOpenAd?.dispose();
          _appOpenAd = ad;
          _loadedAt = DateTime.now();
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
              _showing = false;
              FullScreenAdGuard.release();
              if (!_disposed) control.triggerEvent('error', error.toString());
              ad.dispose();
              if (identical(_appOpenAd, ad)) _appOpenAd = null;
              if (!_disposed) _loadAd();
            },
            onAdDismissedFullScreenContent: (ad) {
              _showing = false;
              FullScreenAdGuard.release();
              if (!_disposed) control.triggerEvent('close');
              ad.dispose();
              if (identical(_appOpenAd, ad)) _appOpenAd = null;
              if (!_disposed) _loadAd();
            },
          );
          control.triggerEvent('load', responseInfoToMap(ad));
        },
        onAdFailedToLoad: (error) {
          if (!_disposed) control.triggerEvent('error', error.toString());
        },
      ),
    );
  }

  bool _isFresh() {
    final loadedAt = _loadedAt;
    return loadedAt != null &&
        DateTime.now().difference(loadedAt) < _maxCacheAge;
  }

  Future<void> _showIfFresh() async {
    if (_showing || _disposed) return;
    if (!_isFresh()) {
      _appOpenAd?.dispose();
      _appOpenAd = null;
      _loadedAt = null;
      _loadAd();
      return;
    }
    final ad = _appOpenAd;
    if (ad != null && FullScreenAdGuard.tryClaim()) {
      _appOpenAd = null;
      _showing = true;
      try {
        await ad.show();
      } catch (_) {
        _showing = false;
        FullScreenAdGuard.release();
        rethrow;
      }
    }
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case 'show':
        if (_appOpenAd == null || !_isFresh()) {
          if (_appOpenAd != null) {
            _appOpenAd!.dispose();
            _appOpenAd = null;
            _loadedAt = null;
          }
          _loadAd();
          throw StateError(
            'AppOpenAd is not loaded or has expired. Wait for on_load before calling show().',
          );
        }
        if (FullScreenAdGuard.isShowing) {
          throw StateError('Another full-screen ad is currently showing.');
        }
        await _showIfFresh();
        return null;
      default:
        throw Exception('Unknown AppOpenAd method: $name');
    }
  }

  @override
  void dispose() {
    _disposed = true;
    control.removeInvokeMethodListener(_invokeMethod);
    _appStateSubscription?.cancel();
    AppStateEventNotifier.stopListening();
    _appOpenAd?.dispose();
    _appOpenAd = null;
    super.dispose();
  }
}
