from dataclasses import field
from typing import Optional

import flet as ft
from flet_ads.full_screen_ad import FullScreenAd
from flet_ads.types import AdManagerAdRequest, AdManagerAppEvent

__all__ = ["AdManagerInterstitialAd"]


@ft.control("AdManagerInterstitialAd")
class AdManagerInterstitialAd(FullScreenAd):
    """
    An :class:`~flet_ads.InterstitialAd` served by
    [Google Ad Manager](https://admanager.google.com).

    Example: Test IDs
        Ad Manager [provides](https://developers.google.com/ad-manager/mobile-ads-sdk/flutter/interstitial#always_test_with_test_ads)
        a unit ID for testing purposes, for both Android and iOS:
        `"/21775744923/example/interstitial"`.

        Remember to replace it in production.
    """  # noqa: E501

    request: AdManagerAdRequest = field(default_factory=lambda: AdManagerAdRequest())
    """
    Targeting information used to fetch an ad.
    """

    on_app_event: Optional[
        ft.EventHandler[AdManagerAppEvent["AdManagerInterstitialAd"]]
    ] = None
    """
    Called when the creative sends a message to the app.
    """
