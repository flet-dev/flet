import 'package:collection/collection.dart';
import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
import 'package:material_ui/material_ui.dart';

import '../utils/ads.dart';
import '../utils/native.dart';
import 'inline_ad.dart';

/// Shows a native ad rendered with one of the plugin's templates.
class NativeAdControl extends StatefulWidget {
  final Control control;

  const NativeAdControl({super.key, required this.control});

  @override
  State<NativeAdControl> createState() => _NativeAdControlState();
}

class _NativeAdControlState extends InlineAdState<NativeAdControl> {
  @override
  Control get control => widget.control;

  @override
  List<String> get adProperties => const [
        "unit_id",
        "request",
        "template_style",
        "ad_choices_placement",
        "media_aspect_ratio",
        "start_muted",
      ];

  @override
  Future<AdWithView?> createAd(int width) async => NativeAd(
        adUnitId: control.getString("unit_id")!,
        request: parseAdRequest(control.get("request")),
        nativeTemplateStyle: parseNativeTemplateStyle(
          control.get("template_style"),
          Theme.of(context),
        ),
        nativeAdOptions: NativeAdOptions(
          adChoicesPlacement: AdChoicesPlacement.values.firstWhereOrNull(
            (e) => e.name == control.getString("ad_choices_placement"),
          ),
          mediaAspectRatio: MediaAspectRatio.values.firstWhereOrNull(
            (e) => e.name == control.getString("media_aspect_ratio"),
          ),
          videoOptions: VideoOptions(
            startMuted: control.getBool("start_muted", true),
          ),
        ),
        listener: NativeAdListener(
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

  @override
  Future<Size?> getAdSize(AdWithView ad) async => null;

  @override
  Widget buildAd(AdWithView ad) => CustomSingleChildLayout(
        delegate: _NativeTemplateLayout(
          isSmall: control.get("template_style")?["template_type"] == "small",
          platform: defaultTargetPlatform,
        ),
        child: super.buildAd(ad),
      );
}

/// Sizes a template by the width it gets.
///
/// Unlike a `LayoutBuilder`, it also works in dialogs, which measure their
/// content.
class _NativeTemplateLayout extends SingleChildLayoutDelegate {
  final bool isSmall;
  final TargetPlatform platform;

  const _NativeTemplateLayout({required this.isSmall, required this.platform});

  @override
  Size getSize(BoxConstraints constraints) {
    final width = constraints.constrainWidth(400);
    return Size(
      width,
      constraints.constrainHeight(
        getNativeTemplateHeight(width, isSmall: isSmall, platform: platform),
      ),
    );
  }

  @override
  BoxConstraints getConstraintsForChild(BoxConstraints constraints) =>
      BoxConstraints.tight(getSize(constraints));

  @override
  bool shouldRelayout(_NativeTemplateLayout oldDelegate) =>
      isSmall != oldDelegate.isSmall || platform != oldDelegate.platform;
}
