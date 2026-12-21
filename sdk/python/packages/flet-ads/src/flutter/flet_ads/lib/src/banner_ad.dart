import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ads.dart';
import 'inline_ad.dart';

/// Shows an AdMob banner.
class BannerAdControl extends StatefulWidget {
  final Control control;

  const BannerAdControl({super.key, required this.control});

  @override
  State<BannerAdControl> createState() => _BannerAdControlState();
}

class _BannerAdControlState extends InlineAdState<BannerAdControl> {
  @override
  Control get control => widget.control;

  @override
  List<String> get adProperties => const [
        "unit_id",
        "request",
        "size",
        "collapsible",
      ];

  @override
  bool get usesWidth => isAdaptiveSize(control.get("size"));

  @override
  String? getWidthKey(int width) =>
      getAdSizesKey([control.get("size")], width, maxHeight: maxHeight);

  @override
  int? getPreferredWidth(int width) =>
      widestFixedAdWidth([control.get("size")], width, maxHeight: maxHeight);

  @override
  Future<AdWithView?> createAd(int width) async {
    final size = await parseAdSize(
      control.get("size"),
      width,
      maxHeight: maxHeight,
    );
    if (size == null) return null;
    final collapsible = control.getString("collapsible");
    return BannerAd(
      adUnitId: control.getString("unit_id")!,
      request: parseAdRequest(
        control.get("request"),
        extras: collapsible == null ? null : {"collapsible": collapsible},
      ),
      size: size,
      listener: BannerAdListener(
        onAdLoaded: onLoaded,
        onAdFailedToLoad: onFailed,
        onAdOpened: (ad) => trigger(ad, "open"),
        onAdClosed: (ad) => trigger(ad, "close"),
        onAdClicked: (ad) => trigger(ad, "click"),
        onAdImpression: (ad) => trigger(ad, "impression"),
        onAdWillDismissScreen: (ad) => trigger(ad, "will_dismiss"),
        onPaidEvent: (ad, value, precision, currency) =>
            trigger(ad, "paid", paidEventData(value, precision, currency)),
      ),
    );
  }

  @override
  Future<Size?> getAdSize(AdWithView ad) async {
    final banner = ad as BannerAd;
    final size = await banner.getPlatformAdSize() ?? banner.size;
    return Size(size.width.toDouble(), size.height.toDouble());
  }
}
