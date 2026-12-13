import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
import 'package:material_ui/material_ui.dart';

import '../utils/ad_events.dart';
import '../utils/ads.dart';
import '../utils/native.dart';

class NativeAdControl extends StatefulWidget {
  final Control control;

  const NativeAdControl({super.key, required this.control});

  @override
  State<NativeAdControl> createState() => _NativeAdControlState();
}

class _NativeAdControlState extends State<NativeAdControl> with FletStoreMixin {
  static const _androidTestAdUnitId = 'ca-app-pub-3940256099942544/2247696110';
  static const _iosTestAdUnitId = 'ca-app-pub-3940256099942544/3986624511';

  NativeAd? _nativeAd;
  String? _adConfigurationKey;
  bool _dependenciesInitialized = false;
  int _generation = 0;

  String _getConfigurationKey(Control control) => jsonEncode({
    'unit_id': control.getString(
      'unit_id',
      isIOSMobile() ? _iosTestAdUnitId : _androidTestAdUnitId,
    ),
    'factory_id': control.getString('factory_id'),
    'template_style': control.get('template_style'),
    'request': control.get('request'),
    'options': control.get('options'),
  });

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_dependenciesInitialized) {
      _dependenciesInitialized = true;
      _loadAd();
    }
  }

  @override
  void didUpdateWidget(covariant NativeAdControl oldWidget) {
    super.didUpdateWidget(oldWidget);
    final configurationKey = _getConfigurationKey(widget.control);
    if (configurationKey != _adConfigurationKey) {
      _disposeAd();
      _loadAd();
    }
  }

  void _loadAd() {
    final control = widget.control;
    final configurationKey = _getConfigurationKey(control);
    final factoryId = control.getString('factory_id');
    final templateStyle = parseNativeTemplateStyle(
      control.get('template_style'),
      Theme.of(context),
    );
    if ((factoryId == null) == (templateStyle == null)) {
      control.triggerEvent(
        'error',
        'Set exactly one of factory_id or template_style.',
      );
      return;
    }

    final generation = ++_generation;
    _adConfigurationKey = configurationKey;
    final ad = NativeAd(
      adUnitId: control.getString(
        'unit_id',
        isIOSMobile() ? _iosTestAdUnitId : _androidTestAdUnitId,
      )!,
      factoryId: factoryId,
      nativeAdOptions: parseNativeAdOptions(control.get('options')),
      listener: NativeAdListener(
        onAdLoaded: (ad) {
          if (!mounted ||
              generation != _generation ||
              !identical(ad, _nativeAd)) {
            ad.dispose();
            return;
          }
          control.triggerEvent('load', responseInfoToMap(ad));
          setState(() {});
        },
        onAdFailedToLoad: (ad, error) {
          if (generation != _generation || !identical(ad, _nativeAd)) {
            ad.dispose();
            return;
          }
          if (mounted) control.triggerEvent('error', error.toString());
          _nativeAd = null;
          ad.dispose();
          if (mounted) setState(() {});
        },
        onAdClicked: (ad) {
          if (mounted && identical(ad, _nativeAd))
            control.triggerEvent('click');
        },
        onAdImpression: (ad) {
          if (mounted && identical(ad, _nativeAd))
            control.triggerEvent('impression');
        },
        onAdClosed: (ad) {
          if (mounted && identical(ad, _nativeAd))
            control.triggerEvent('close');
        },
        onAdOpened: (ad) {
          if (mounted && identical(ad, _nativeAd)) control.triggerEvent('open');
        },
        onAdWillDismissScreen: (ad) {
          if (mounted && identical(ad, _nativeAd))
            control.triggerEvent('will_dismiss');
        },
        onPaidEvent:
            (
              Ad ad,
              double valueMicros,
              PrecisionType precision,
              String currencyCode,
            ) {
              if (!mounted || !identical(ad, _nativeAd)) return;
              control.triggerEvent('paid', {
                'value': valueMicros / 1000000,
                'precision': precision.name,
                'currency_code': currencyCode,
              });
            },
      ),
      request: parseAdRequest(control.get('request'), const AdRequest())!,
      nativeTemplateStyle: templateStyle,
    );
    _nativeAd = ad;
    ad.load();
  }

  void _disposeAd() {
    ++_generation;
    final ad = _nativeAd;
    _nativeAd = null;
    ad?.dispose();
  }

  @override
  void dispose() {
    _disposeAd();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final ad = _nativeAd;
    return LayoutControl(
      control: widget.control,
      child: ad == null ? const SizedBox.shrink() : AdWidget(ad: ad),
    );
  }
}
