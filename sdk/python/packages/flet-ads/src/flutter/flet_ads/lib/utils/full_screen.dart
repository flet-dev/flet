import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import 'ads.dart';

/// Whether a full-screen ad is being shown, by any service of any page.
bool _showing = false;

/// Throws a [StateError] if a full-screen ad is being shown.
void ensureNoFullScreenAd() {
  if (_showing) throw StateError("Another full-screen ad is being shown.");
}

/// Shows [ad] over the app, sending its events to [control].
///
/// Throws a [StateError] if another full-screen ad is being shown, leaving [ad]
/// to the caller. Otherwise calls [onAccepted], and disposes [ad] when it is
/// closed or can't be shown, then calls [onDone].
Future<void> showFullScreenAd(
  AdWithoutView ad,
  Control control, {
  VoidCallback? onAccepted,
  VoidCallback? onDone,
}) async {
  ensureNoFullScreenAd();
  _showing = true;
  onAccepted?.call();

  var done = false;
  void finish() {
    if (done) return;
    done = true;
    _showing = false;
    ad.dispose();
    onDone?.call();
  }

  FullScreenContentCallback<T> contentCallback<T extends Ad>() =>
      FullScreenContentCallback<T>(
        onAdShowedFullScreenContent: (_) => control.triggerEvent("open"),
        onAdImpression: (_) => control.triggerEvent("impression"),
        onAdClicked: (_) => control.triggerEvent("click"),
        onAdDismissedFullScreenContent: (_) {
          control.triggerEvent("close");
          finish();
        },
        onAdFailedToShowFullScreenContent: (_, error) {
          control.triggerEvent("error", errorEventData(error));
          finish();
        },
      );

  void onReward(AdWithoutView _, RewardItem reward) => control.triggerEvent(
        "reward",
        {"type": reward.type, "amount": reward.amount},
      );

  ad.onPaidEvent = (_, valueMicros, precision, currencyCode) =>
      control.triggerEvent(
          "paid", paidEventData(valueMicros, precision, currencyCode));

  try {
    await ad.setImmersiveMode(control.getBool("immersive_mode", false)!);
    final verification = parseServerSideVerification(
      control.get("server_side_verification"),
    );
    switch (ad) {
      case InterstitialAd():
        ad.fullScreenContentCallback = contentCallback();
        await ad.show();
      case AdManagerInterstitialAd():
        ad.fullScreenContentCallback = contentCallback();
        await ad.show();
      case AppOpenAd():
        ad.fullScreenContentCallback = contentCallback();
        await ad.show();
      case RewardedAd():
        ad.fullScreenContentCallback = contentCallback();
        if (verification != null) await ad.setServerSideOptions(verification);
        await ad.show(onUserEarnedReward: onReward);
      case RewardedInterstitialAd():
        ad.fullScreenContentCallback = contentCallback();
        if (verification != null) await ad.setServerSideOptions(verification);
        await ad.show(onUserEarnedReward: onReward);
      default:
        throw UnsupportedError("${ad.runtimeType} can't be shown full screen.");
    }
  } catch (_) {
    finish();
    rethrow;
  }
}
