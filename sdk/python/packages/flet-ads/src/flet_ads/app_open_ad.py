import flet as ft
from flet_ads.full_screen_ad import FullScreenAd

__all__ = ["AppOpenAd"]


@ft.control("AppOpenAd")
class AppOpenAd(FullScreenAd):
    """
    A full-screen ad shown when users open the app or come back to it.

    By default, a loaded ad is shown each time the app returns from the background, and
    the next one is loaded automatically after it. To show one while the app starts,
    call :meth:`~flet_ads.FullScreenAd.show` in :attr:`~flet_ads.BaseAd.on_load`, while
    your loading screen is still visible.

    Example: Test IDs
        AdMob [provides](https://developers.google.com/admob/flutter/app-open#always_test_with_test_ads)
        unit IDs for testing purposes. Set :attr:`~flet_ads.BaseAd.unit_id`
        to the appropriate value based on the platform you're testing on:

        - Android: `"ca-app-pub-3940256099942544/9257395921"`
        - iOS: `"ca-app-pub-3940256099942544/5575463023"`

        Remember to replace them in production.
    """  # noqa: E501

    show_on_foreground: bool = True
    """
    Whether to show the loaded ad when the app returns from the background.

    Set it to `False` while an interruption is unwelcome, for example during a payment.
    Nothing is shown if no ad is loaded or another full-screen ad is being shown.
    """
