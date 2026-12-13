from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.base_ad import BaseAd
from flet_ads.types import BannerAdSize, CollapsiblePlacement, PaidAdEvent


@ft.control("BannerAd")
class BannerAd(ft.LayoutControl, BaseAd):
    """
    Displays a banner ad.

    Set :attr:`adaptive` to ``True`` to request an anchored adaptive banner
    sized to the available screen width. The default ``False`` preserves the
    fixed standard banner size.

    Example: Test IDs
        AdMob [provides](https://developers.google.com/admob/flutter/banner#always_test_with_test_ads)
        unit IDs for testing purposes. Set :attr:`unit_id` to the appropriate value
        based on the platform you're testing on:

        - Android: `"ca-app-pub-3940256099942544/9214589741"`
        - iOS: `"ca-app-pub-3940256099942544/2435281174"`

        Remember to replace them in production.

    Raises:
        FletUnsupportedPlatformException: When this control is used on a web
            and/or non-mobile platform.
    """

    def __new__(cls, *args, **kwargs):
        # Desktop test mode: on a computer return a test banner.
        if _dt.should_replace_banner():
            return _dt.create_desktop_banner(cls.__name__, kwargs)
        return super().__new__(cls)

    on_will_dismiss: Optional[ft.ControlEventHandler["BannerAd"]] = None
    """
    Called before dismissing a full screen view.

    Note:
        Only available on iOS.
    """

    on_paid: Optional[ft.ControlEventHandler[PaidAdEvent["BannerAd"]]] = None
    """
    Called when this ad is estimated to have earned money.

    Available for allowlisted accounts only.
    """

    adaptive: bool = False
    """Whether to use an anchored adaptive size instead of ``AdSize.banner``."""

    size: BannerAdSize = BannerAdSize.BANNER
    """Fixed size, used when neither adaptive option is enabled."""

    inline_adaptive: bool = False
    """Use an inline adaptive size, for banners inside scrollable content."""

    collapsible: Optional[CollapsiblePlacement] = None
    """Request a collapsible banner. Use together with `adaptive`."""
