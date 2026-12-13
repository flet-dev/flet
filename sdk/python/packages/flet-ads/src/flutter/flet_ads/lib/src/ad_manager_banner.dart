import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';

class AdManagerBannerAdControl extends StatefulWidget {
  final Control control;

  const AdManagerBannerAdControl({super.key, required this.control});

  @override
  State<AdManagerBannerAdControl> createState() => _State();
}

class _State extends State<AdManagerBannerAdControl> {
  AdManagerBannerAd? _ad;
  String? _key;
  AdSize? _size;
  double? _fluidHeight;
  bool _loaded = false;

  String _configurationKey() => jsonEncode([
    widget.control.getString('unit_id'),
    widget.control.get('request'),
    widget.control.get('sizes'),
    widget.control.getBool('fluid'),
  ]);

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(covariant AdManagerBannerAdControl oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (_configurationKey() != _key) {
      _ad?.dispose();
      _load();
    }
  }

  bool _isCurrent(Ad ad) => mounted && identical(ad, _ad);

  void _load() {
    final control = widget.control;
    _key = _configurationKey();
    _loaded = false;
    _size = null;
    _fluidHeight = null;

    final listener = AdManagerBannerAdListener(
      onAdLoaded: (ad) async {
        if (!_isCurrent(ad)) return;
        final size = control.getBool('fluid') ?? false
            ? null
            : await (ad as AdManagerBannerAd).getPlatformAdSize();
        if (!_isCurrent(ad)) return;
        setState(() {
          _size = size;
          _loaded = true;
        });
        control.triggerEvent('load', responseInfoToMap(ad));
      },
      onAdFailedToLoad: (ad, error) {
        ad.dispose();
        if (!_isCurrent(ad)) return;
        setState(() => _ad = null);
        control.triggerEvent('error', error.toString());
      },
      onAppEvent: (ad, name, data) {
        if (_isCurrent(ad)) {
          control.triggerEvent('app_event', {'name': name, 'info': data});
        }
      },
      onAdOpened: (ad) {
        if (_isCurrent(ad)) control.triggerEvent('open');
      },
      onAdClosed: (ad) {
        if (_isCurrent(ad)) control.triggerEvent('close');
      },
      onAdClicked: (ad) {
        if (_isCurrent(ad)) control.triggerEvent('click');
      },
      onAdImpression: (ad) {
        if (_isCurrent(ad)) control.triggerEvent('impression');
      },
      onPaidEvent: (ad, valueMicros, precision, currencyCode) {
        if (!_isCurrent(ad)) return;
        control.triggerEvent('paid', {
          'value': valueMicros / 1000000,
          'precision': precision.name,
          'currency_code': currencyCode,
        });
      },
    );

    final unitId = control.getString('unit_id')!;
    final request = parseAdManagerAdRequest(control.get('request'));
    final ad = control.getBool('fluid') ?? false
        ? FluidAdManagerBannerAd(
            adUnitId: unitId,
            request: request,
            listener: listener,
            onFluidAdHeightChangedListener: (ad, height) {
              if (_isCurrent(ad)) setState(() => _fluidHeight = height);
            },
          )
        : AdManagerBannerAd(
            adUnitId: unitId,
            request: request,
            listener: listener,
            sizes: (control.get('sizes') as List)
                .map((s) => AdSize(width: s['width'], height: s['height']))
                .toList(),
          );
    _ad = ad;
    ad.load();
  }

  @override
  void dispose() {
    _ad?.dispose();
    _ad = null;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final ad = _ad;
    Widget child = const SizedBox.shrink();
    if (ad is FluidAdManagerBannerAd) {
      child = SizedBox(
        height: _fluidHeight ?? 1,
        child: FluidAdWidget(ad: ad),
      );
    } else if (ad != null && _loaded) {
      child = SizedBox(
        width: _size?.width.toDouble(),
        height: _size?.height.toDouble(),
        child: AdWidget(ad: ad),
      );
    }
    return LayoutControl(control: widget.control, child: child);
  }
}
