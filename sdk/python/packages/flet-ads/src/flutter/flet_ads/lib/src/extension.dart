import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import 'ad_manager_banner.dart';
import 'ad_manager_interstitial.dart';
import 'ad_preloader.dart';
import 'app_open.dart';
import 'banner.dart';
import 'consent_manager.dart';
import 'interstitial.dart';
import 'mobile_ads.dart';
import 'native.dart';
import 'request_configuration.dart';
import 'rewarded.dart';
import 'rewarded_interstitial.dart';

class Extension extends FletExtension {
  @override
  void ensureInitialized() {
    if (isMobilePlatform()) {
      MobileAds.instance.initialize();
    }
  }

  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "AdPreloader":
        return AdPreloaderService(control: control);
      case "AdManagerInterstitialAd":
        return AdManagerInterstitialAdService(control: control);
      case "MobileAds":
        return MobileAdsService(control: control);
      case "InterstitialAd":
        return InterstitialAdService(control: control);
      case "ConsentManager":
        return ConsentManagerService(control: control);
      case "RewardedAd":
        return RewardedAdService(control: control);
      case "RewardedInterstitialAd":
        return RewardedInterstitialAdService(control: control);
      case "RequestConfiguration":
        return RequestConfigurationService(control: control);
      case "AppOpenAd":
        return AppOpenAdService(control: control);
      default:
        return null;
    }
  }

  @override
  Widget? createWidget(Key? key, Control control) {
    switch (control.type) {
      case "AdManagerBannerAd":
        return AdManagerBannerAdControl(control: control);
      case "BannerAd":
        return BannerAdControl(control: control);
      case "NativeAd":
        return NativeAdControl(control: control);
      default:
        return null;
    }
  }
}
