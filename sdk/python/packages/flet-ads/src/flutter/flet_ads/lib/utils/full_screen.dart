import 'dart:async';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import 'ads.dart';

/// Whether a full-screen ad is being shown, by any service of any page.
bool _showing = false;

/// How long a closed rewarded ad that hasn't reported its reward is kept, for
/// the reward to arrive: the mediation source decides whether it comes before
/// or after the ad is closed.
@visibleForTesting
Duration lateRewardTimeout = const Duration(seconds: 30);

/// Throws a [StateError] if a full-screen ad is being shown.
void ensureNoFullScreenAd() {
  if (_showing) throw StateError("Another full-screen ad is being shown.");
}

/// Takes the full-screen slot before an ad to show is fetched, so that no
/// other ad is fetched meanwhile. Pass `reserved: true` to [showFullScreenAd],
/// or call [releaseFullScreenAd] if there is no ad to show.
///
/// Throws a [StateError] if a full-screen ad is being shown.
void reserveFullScreenAd() {
  ensureNoFullScreenAd();
  _showing = true;
}

/// Frees the slot taken by [reserveFullScreenAd] when no ad is shown.
void releaseFullScreenAd() {
  _showing = false;
}

/// Shows [ad] over the app, sending its events to [control].
///
/// Throws a [StateError] if another full-screen ad is being shown, leaving [ad]
/// to the caller, unless [reserved] says the caller took the slot with
/// [reserveFullScreenAd]. Otherwise calls [onAccepted], and calls [onDone] when
/// [ad] is closed or can't be shown. [ad] is disposed then, except for a rewarded ad
/// closed before its reward: it is kept until the reward arrives, for at most
/// [lateRewardTimeout].
Future<void> showFullScreenAd(
  AdWithoutView ad,
  Control control, {
  VoidCallback? onAccepted,
  VoidCallback? onDone,
  bool reserved = false,
}) async {
  if (!reserved) reserveFullScreenAd();
  onAccepted?.call();

  final rewarded = ad is RewardedAd || ad is RewardedInterstitialAd;
  var rewardEarned = false;
  var done = false;
  var disposed = false;
  Timer? lateRewardTimer;

  void disposeAd() {
    if (disposed) return;
    disposed = true;
    lateRewardTimer?.cancel();
    ad.dispose();
  }

  /// Frees the full-screen slot, and disposes [ad] unless [keepForReward]
  /// and its reward hasn't arrived yet.
  void finish({bool keepForReward = false}) {
    if (done) return;
    done = true;
    _showing = false;
    if (keepForReward && rewarded && !rewardEarned) {
      lateRewardTimer = Timer(lateRewardTimeout, disposeAd);
    } else {
      disposeAd();
    }
    onDone?.call();
  }

  FullScreenContentCallback<T> contentCallback<T extends Ad>() =>
      FullScreenContentCallback<T>(
        onAdShowedFullScreenContent: (_) => control.triggerEvent("open"),
        onAdImpression: (_) => control.triggerEvent("impression"),
        onAdClicked: (_) => control.triggerEvent("click"),
        onAdDismissedFullScreenContent: (_) {
          control.triggerEvent("close");
          finish(keepForReward: true);
        },
        onAdFailedToShowFullScreenContent: (_, error) {
          control.triggerEvent("error", errorEventData(error));
          finish();
        },
      );

  void onReward(AdWithoutView _, RewardItem reward) {
    rewardEarned = true;
    control.triggerEvent(
      "reward",
      {"type": reward.type, "amount": reward.amount},
    );
    if (done) disposeAd();
  }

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
