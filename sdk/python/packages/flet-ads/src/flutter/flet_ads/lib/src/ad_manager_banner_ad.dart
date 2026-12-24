import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import '../utils/ads.dart';
import 'inline_ad.dart';

/// Shows a Google Ad Manager banner.
class AdManagerBannerAdControl extends StatefulWidget {
  final Control control;

  const AdManagerBannerAdControl({super.key, required this.control});

  @override
  State<AdManagerBannerAdControl> createState() =>
      _AdManagerBannerAdControlState();
}

class _AdManagerBannerAdControlState
    extends InlineAdState<AdManagerBannerAdControl> {
  @override
  Control get control => widget.control;

  @override
  List<String> get adProperties => const [
        "unit_id",
        "request",
        "sizes",
        "fluid",
      ];

  bool get _fluid => control.getBool("fluid", false)!;

  List get _sizes => control.get("sizes") as List? ?? const ["banner"];

  @override
  bool get usesWidth => !_fluid && _sizes.any(isAdaptiveSize);

  @override
  bool get fillsWidth => _fluid || usesWidth;

  @override
  String? getWidthKey(int width) =>
      _fluid ? null : getAdSizesKey(_sizes, width, maxHeight: maxHeight);

  @override
  int? getPreferredWidth(int width) =>
      _fluid ? null : widestFixedAdWidth(_sizes, width, maxHeight: maxHeight);

  @override
  Future<AdWithView?> createAd(int width) async {
    final unitId = control.getString("unit_id")!;
    final request = parseAdManagerAdRequest(control.get("request"));
    final listener = AdManagerBannerAdListener(
      onAdLoaded: onLoaded,
      onAdFailedToLoad: onFailed,
      onAdOpened: (ad) => trigger(ad, "open"),
      onAdClosed: (ad) => trigger(ad, "close"),
      onAdClicked: (ad) => trigger(ad, "click"),
      onAdImpression: (ad) => trigger(ad, "impression"),
      onPaidEvent: (ad, value, precision, currency) =>
          trigger(ad, "paid", paidEventData(value, precision, currency)),
      onAppEvent: (ad, name, info) =>
          trigger(ad, "app_event", {"event_name": name, "info": info}),
    );
    if (_fluid) {
      return FluidAdManagerBannerAd(
        adUnitId: unitId,
        request: request,
        listener: listener,
      );
    }
    final sizes = [
      for (final size in _sizes)
        await parseAdSize(size, width, maxHeight: maxHeight),
    ].nonNulls.toList();
    if (sizes.isEmpty) return null;
    return AdManagerBannerAd(
      adUnitId: unitId,
      request: request,
      listener: listener,
      sizes: sizes,
    );
  }

  @override
  Future<Size?> getAdSize(AdWithView ad) async {
    if (ad is! AdManagerBannerAd || ad is FluidAdManagerBannerAd) return null;
    final size = await ad.getPlatformAdSize() ?? ad.sizes.first;
    return Size(size.width.toDouble(), size.height.toDouble());
  }

  @override
  Widget buildAd(AdWithView ad) =>
      ad is FluidAdManagerBannerAd ? FluidAdWidget(ad: ad) : super.buildAd(ad);
}
