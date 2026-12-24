import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';

import 'ad_manager_banner_ad.dart';
import 'ad_preloader.dart';
import 'app_open_ad.dart';
import 'banner_ad.dart';
import 'consent_manager.dart';
import 'full_screen_ad.dart';
import 'mobile_ads.dart';
import 'native_ad.dart';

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
      case "AdManagerInterstitialAd":
      case "InterstitialAd":
      case "RewardedAd":
      case "RewardedInterstitialAd":
        return FullScreenAdService(control: control);
      case "AdPreloader":
        return AdPreloaderService(control: control);
      case "AppOpenAd":
        return AppOpenAdService(control: control);
      case "ConsentManager":
        return ConsentManagerService(control: control);
      case "MobileAds":
        return MobileAdsService(control: control);
      default:
        return null;
    }
  }

  @override
  Widget? createWidget(Key? key, Control control) {
    switch (control.type) {
      case "AdManagerBannerAd":
        return AdManagerBannerAdControl(key: key, control: control);
      case "BannerAd":
        return BannerAdControl(key: key, control: control);
      case "NativeAd":
        return NativeAdControl(key: key, control: control);
      default:
        return null;
    }
  }
}
