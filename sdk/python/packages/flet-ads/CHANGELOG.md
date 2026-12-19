# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](http://semver.org/spec/v2.0.0.html).

## 1.2.0

### Added

- `RewardedAd`, `RewardedInterstitialAd` and `AppOpenAd`: full-screen ads that give a reward, or show when users return to the app ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `NativeAd`: an ad within the layout, with colors and fonts that match the app ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `AdManagerBannerAd` and `AdManagerInterstitialAd`: ads from Google Ad Manager ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `AdPreloader`: keeps several interstitial, rewarded or app open ads ready to show ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `MobileAds`: settings that apply to all ads, such as the content rating, test devices and sound, and the ad inspector ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `BannerAd.size`: the fixed sizes `BANNER`, `LARGE_BANNER`, `MEDIUM_RECTANGLE`, `FULL_BANNER` and `LEADERBOARD`, and the adaptive sizes `ANCHORED_ADAPTIVE` and `INLINE_ADAPTIVE` ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `BannerAd.max_height` limits the height of `INLINE_ADAPTIVE` ads ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `BannerAd.collapsible`: shows the banner expanded at first ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `InterstitialAd.load()` loads the next ad, so one instance can show several ads, and `InterstitialAd.immersive_mode` hides the system bars on Android ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `on_load` events have the ad's `response_id` and `adapter`, and `on_error` events have the error's `message`, `code` and `domain` ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.

### Changed

- **Breaking:** `PaidAdEvent.value` is in units of `currency_code` instead of micros: remove any division by 1,000,000 ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `BannerAd` takes the size of its ad. `width` and `height` reserve space for it, and no longer cut it off ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.

### Fixed

- `BannerAd` without `width` and `height` breaking the page layout ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
- `BannerAd` requesting a new ad on every rebuild, and in a loop after a failed request ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.

## 0.86.0

### Added

- New `ConsentManager` service for gathering and managing user consent for ads (e.g. GDPR/EEA) via Google's User Messaging Platform (UMP): request consent updates, present the consent and privacy options forms, and read the consent status before requesting ads ([#6569](https://github.com/flet-dev/flet/issues/6569), [#6615](https://github.com/flet-dev/flet/pull/6615)) by @ndonkoHenri.

## 0.82.0

### Changed

- Refactored ads controls: `BaseAd` is now based on `flet.BaseControl`, `InterstitialAd` is now a `flet.Service`, `BannerAd` is now a `flet.LayoutControl`, and examples were updated ([#6194](https://github.com/flet-dev/flet/issues/6194), [#6235](https://github.com/flet-dev/flet/pull/6235)).

## 0.80.0

### Added

- Deployed online documentation: https://flet-dev.github.io/flet-ads/

### Changed

- Refactored all controls to use `@flet.control` dataclass-style definition.

## 0.1.0

Initial release.
