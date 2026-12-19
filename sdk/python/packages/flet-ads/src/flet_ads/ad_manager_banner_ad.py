from dataclasses import field
from typing import Optional, Union

import flet as ft
from flet_ads.base_ad import BaseAd
from flet_ads.types import AdManagerAdRequest, AdManagerAppEvent, BannerAdSize

__all__ = ["AdManagerBannerAd"]


@ft.control("AdManagerBannerAd")
class AdManagerBannerAd(ft.LayoutControl, BaseAd):
    """
    A :class:`~flet_ads.BannerAd` served by
    [Google Ad Manager](https://admanager.google.com).

    :attr:`~flet.LayoutControl.width` and :attr:`~flet.LayoutControl.height` reserve
    space for the ad, without resizing it. The adaptive sizes and :attr:`fluid` ads also
    use `width` as the width to fill, or the parent's width if that is smaller, so the
    ad is never cut off.

    Example: Test IDs
        Ad Manager [provides](https://developers.google.com/ad-manager/mobile-ads-sdk/flutter/banner#always_test_with_test_ads)
        a unit ID for testing purposes, for both Android and iOS:
        `"/21775744923/example/adaptive-banner"`.

        Remember to replace it in production.
    """  # noqa: E501

    request: AdManagerAdRequest = field(default_factory=lambda: AdManagerAdRequest())
    """
    Targeting information used to fetch an ad.
    """

    sizes: list[Union[BannerAdSize, ft.Size]] = field(
        default_factory=lambda: [BannerAdSize.BANNER]
    )
    """
    The sizes the ad may have: standard ones, or your own as :class:`~flet.Size`.

    The control takes the size of the ad that is served. Fixed sizes wider than
    the control's parent, the screen or :attr:`~flet.LayoutControl.max_width`, or
    higher than :attr:`~flet.LayoutControl.max_height`, are left out of the request.
    If the list includes an adaptive size, :attr:`~flet.LayoutControl.width` also
    limits the requested sizes. With fixed sizes alone, `width` only reserves space.
    `max_height` also limits :attr:`flet_ads.BannerAdSize.INLINE_ADAPTIVE` ads.

    In a dialog, set :attr:`~flet.LayoutControl.width` to use an adaptive size. Ignored
    if :attr:`fluid` is `True`.
    """

    fluid: bool = False
    """
    Whether the ad fills the available width and chooses its own height.
    """

    on_app_event: Optional[ft.EventHandler[AdManagerAppEvent["AdManagerBannerAd"]]] = (
        None
    )
    """
    Called when the creative sends a message to the app.
    """

    def init(self):
        super().init()
        self._internals["skip_properties"] = [
            "width",
            "height",
            "max_width",
            "max_height",
        ]
