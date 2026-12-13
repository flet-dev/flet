from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.base_ad import BaseAd
from flet_ads.types import PaidAdEvent


@ft.control("InterstitialAd")
class InterstitialAd(ft.Service, BaseAd):
    """
    Displays a full-screen interstitial ad.

    Note:
        Each instance is allowed to be shown (using :meth:`show`) only once.
        To show another ad, create a new instance. Reusing an already-shown instance
        will result in errors or unexpected behavior.

    Example: Test IDs
        AdMob [provides](https://developers.google.com/admob/flutter/banner#always_test_with_test_ads)
        unit IDs for testing purposes. Set :attr:`~flet_ads.BaseAd.unit_id`
        to the appropriate value based on the platform you're testing on:

        - Android: `"ca-app-pub-3940256099942544/1033173712"`
        - iOS: `"ca-app-pub-3940256099942544/4411468910"`

        Remember to replace them in production.

    Raises:
        FletUnsupportedPlatformException: When using this control on a
            web and/or non-mobile platform.
    """  # noqa: E501

    on_paid: Optional[ft.ControlEventHandler[PaidAdEvent["InterstitialAd"]]] = None
    """Called when this ad is estimated to have earned money."""

    immersive_mode: bool = False
    """Hide system bars while the ad is shown (Android only)."""

    async def show(self):
        """
        Present the loaded interstitial ad as a full-screen overlay.

        Wait for :attr:`BaseAd.on_load` before calling this method. If the ad
        has not loaded (or has already been shown), the native service reports
        a clear invocation error instead of silently doing nothing.
        """

        # Desktop test mode: simulated ad instead of the native SDK.
        if self._is_sim():
            return await _dt.show_fullscreen(self, "interstitial")
        await self._invoke_method("show")
