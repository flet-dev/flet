import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';

class BannerAdControl extends StatefulWidget {
  final Control control;

  const BannerAdControl({super.key, required this.control});

  @override
  State<BannerAdControl> createState() => _BannerAdControlState();
}

class _BannerAdControlState extends State<BannerAdControl> with FletStoreMixin {
  static const _androidTestAdUnitId = 'ca-app-pub-3940256099942544/9214589741';
  static const _iosTestAdUnitId = 'ca-app-pub-3940256099942544/2435281174';

  BannerAd? _bannerAd;
  String? _loadedAdUnitId;
  String? _loadedRequestKey;
  bool? _loadedAdaptive;
  int? _loadedAdaptiveWidth;
  int _loadGeneration = 0;

  String _getAdUnitId(Control control) => control.getString(
    'unit_id',
    isIOSMobile() ? _iosTestAdUnitId : _androidTestAdUnitId,
  )!;

  String _getRequestKey(Control control) => jsonEncode(control.get('request'));

  bool _isAdaptive(Control control) => control.getBool('adaptive') ?? false;

  AdSize? _platformSize;

  bool _isInline(Control control) =>
      control.getBool('inline_adaptive') ?? false;

  String _getSizeKey(Control control) =>
      '${control.getString('size')}/${_isInline(control)}/${control.getString('collapsible')}';

  String? _loadedSizeKey;

  AdSize _fixedSize(String? value) => switch (value) {
    'large_banner' => AdSize.largeBanner,
    'medium_rectangle' => AdSize.mediumRectangle,
    'full_banner' => AdSize.fullBanner,
    'leaderboard' => AdSize.leaderboard,
    _ => AdSize.banner,
  };

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final adaptive = _isAdaptive(widget.control);
    final width = MediaQuery.sizeOf(context).width.floor();
    if (_bannerAd == null && _loadedAdUnitId == null) {
      _loadAd(width: width);
    } else if ((adaptive || _isInline(widget.control)) &&
        width != _loadedAdaptiveWidth) {
      _disposeAd();
      _loadAd(width: width);
    }
  }

  @override
  void didUpdateWidget(covariant BannerAdControl oldWidget) {
    super.didUpdateWidget(oldWidget);
    final adUnitId = _getAdUnitId(widget.control);
    final requestKey = _getRequestKey(widget.control);
    final adaptive = _isAdaptive(widget.control);
    final width = MediaQuery.sizeOf(context).width.floor();
    if (adUnitId != _loadedAdUnitId ||
        requestKey != _loadedRequestKey ||
        adaptive != _loadedAdaptive ||
        _getSizeKey(widget.control) != _loadedSizeKey ||
        ((adaptive || _isInline(widget.control)) &&
            width != _loadedAdaptiveWidth)) {
      _disposeAd();
      _loadAd(width: width);
    }
  }

  bool _isCurrentAd(Ad ad) => mounted && identical(ad, _bannerAd);

  Future<void> _loadAd({required int width}) async {
    final control = widget.control;
    final adUnitId = _getAdUnitId(control);
    final requestValue = control.get('request');
    final adaptive = _isAdaptive(control);
    final generation = ++_loadGeneration;
    _loadedAdUnitId = adUnitId;
    _loadedRequestKey = jsonEncode(requestValue);
    _loadedAdaptive = adaptive;
    _loadedAdaptiveWidth = adaptive || _isInline(control) ? width : null;
    _loadedSizeKey = _getSizeKey(control);
    _platformSize = null;

    final AdSize size;
    if (adaptive) {
      final adaptiveSize = await AdSize.getLargeAnchoredAdaptiveBannerAdSize(
        width,
      );
      if (!mounted || generation != _loadGeneration) return;
      if (adaptiveSize == null) {
        control.triggerEvent(
          'error',
          'Could not determine an adaptive banner size.',
        );
        return;
      }
      size = adaptiveSize;
    } else if (_isInline(control)) {
      size = AdSize.getCurrentOrientationInlineAdaptiveBannerAdSize(width);
    } else {
      size = _fixedSize(control.getString('size'));
    }

    if (!mounted || generation != _loadGeneration) return;
    final bannerAd = BannerAd(
      adUnitId: adUnitId,
      request: withCollapsible(
        parseAdRequest(requestValue, const AdRequest())!,
        control.getString('collapsible'),
      ),
      size: size,
      listener: BannerAdListener(
        onAdLoaded: (ad) async {
          if (!_isCurrentAd(ad)) return;
          final platformSize = size is InlineAdaptiveSize
              ? await (ad as BannerAd).getPlatformAdSize()
              : null;
          if (!_isCurrentAd(ad)) return;
          setState(() => _platformSize = platformSize);
          control.triggerEvent('load', responseInfoToMap(ad));
        },
        onAdFailedToLoad: (ad, error) {
          if (!_isCurrentAd(ad)) {
            ad.dispose();
            return;
          }
          control.triggerEvent('error', error.toString());
          _bannerAd = null;
          ad.dispose();
          if (mounted) setState(() {});
        },
        onAdOpened: (ad) {
          if (_isCurrentAd(ad)) control.triggerEvent('open');
        },
        onAdClosed: (ad) {
          if (_isCurrentAd(ad)) control.triggerEvent('close');
        },
        onAdClicked: (ad) {
          if (_isCurrentAd(ad)) control.triggerEvent('click');
        },
        onAdWillDismissScreen: (ad) {
          if (_isCurrentAd(ad)) control.triggerEvent('will_dismiss');
        },
        onPaidEvent:
            (
              ad,
              double valueMicros,
              PrecisionType precision,
              String currencyCode,
            ) {
              if (!_isCurrentAd(ad)) return;
              control.triggerEvent('paid', {
                'value': valueMicros / 1000000,
                'precision': precision.name,
                'currency_code': currencyCode,
              });
            },
        onAdImpression: (ad) {
          if (_isCurrentAd(ad)) control.triggerEvent('impression');
        },
      ),
    );
    _bannerAd = bannerAd;
    bannerAd.load();
  }

  void _disposeAd() {
    ++_loadGeneration;
    final ad = _bannerAd;
    _bannerAd = null;
    ad?.dispose();
  }

  @override
  void dispose() {
    _disposeAd();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    debugPrint(
      'BannerAd build: ${widget.control.id} (${widget.control.hashCode})',
    );
    final bannerAd = _bannerAd;
    return LayoutControl(
      control: widget.control,
      child: bannerAd == null
          ? const SizedBox.shrink()
          : _platformSize == null
          ? AdWidget(ad: bannerAd)
          : SizedBox(
              width: _platformSize!.width.toDouble(),
              height: _platformSize!.height.toDouble(),
              child: AdWidget(ad: bannerAd),
            ),
    );
  }
}
