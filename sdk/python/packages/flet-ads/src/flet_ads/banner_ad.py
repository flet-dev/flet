from typing import Optional

import flet as ft
from flet_ads.base_ad import BaseAd
from flet_ads.types import BannerAdSize, CollapsiblePlacement

__all__ = ["BannerAd"]


@ft.control("BannerAd")
class BannerAd(ft.LayoutControl, BaseAd):
    """
    A rectangular ad shown within the app's layout.

    It takes the size of its ad, which is set with :attr:`size`. Without an ad, it takes
    no space.

    :attr:`~flet.LayoutControl.width` and :attr:`~flet.LayoutControl.height` don't
    resize the ad. They reserve space for it, so that the content around it doesn't move
    when the ad loads. The ad is centered in a larger space, and a smaller one grows to
    fit the ad. The adaptive sizes also use `width` as the width to fill.

    Changing :attr:`~flet_ads.BaseAd.unit_id`, :attr:`~flet_ads.BaseAd.request`,
    :attr:`size` or :attr:`collapsible` replaces the ad with a new one.

    If automatic refresh is turned on for the ad unit in AdMob, the ad changes over
    time, and the events are called for each new ad.

    Example: Test IDs
        AdMob [provides](https://developers.google.com/admob/flutter/banner#always_test_with_test_ads)
        unit IDs for testing purposes. Set :attr:`~flet_ads.BaseAd.unit_id` to the
        appropriate value based on the platform you're testing on:

        - Android: `"ca-app-pub-3940256099942544/9214589741"`
        - iOS: `"ca-app-pub-3940256099942544/2435281174"`

        Remember to replace them in production.
    """  # noqa: E501

    size: BannerAdSize = BannerAdSize.BANNER
    """
    The size of the ad.

    The adaptive sizes fit :attr:`~flet.LayoutControl.width` if it is set, or the
    parent's width if that is smaller, and the available width otherwise. When it
    changes, for example because the device is rotated, the ad is replaced with one
    that fits. In a dialog, set `width`.

    :attr:`~flet.LayoutControl.max_height` limits the height of
    :attr:`flet_ads.BannerAdSize.INLINE_ADAPTIVE` ads. It must be at least 32, and
    Google recommends 50 or more. It has no effect on
    :attr:`flet_ads.BannerAdSize.ANCHORED_ADAPTIVE` ads.

    The other sizes are fixed. An ad wider than its parent, the screen or
    :attr:`~flet.LayoutControl.max_width`, or higher than `max_height`, is not
    requested, because it would be cut off: :attr:`~flet_ads.BaseAd.on_error` is
    called instead, and the ad is requested once the parent is wide enough.
    """

    collapsible: Optional[CollapsiblePlacement] = None
    """
    Shows the ad expanded at first, with a button that collapses it to :attr:`size`.

    Set it to the edge of the page the ad is placed at. Use it with
    :attr:`flet_ads.BannerAdSize.ANCHORED_ADAPTIVE`. If no collapsible ad is available,
    a regular one is shown.
    """

    on_will_dismiss: Optional[ft.ControlEventHandler["BannerAd"]] = None
    """
    Called just before :attr:`~flet_ads.BaseAd.on_close`, while the ad still covers the
    screen.

    Note:
        Called only on iOS.
    """

    def init(self):
        super().init()
        self._internals["skip_properties"] = [
            "width",
            "height",
            "max_width",
            "max_height",
        ]
