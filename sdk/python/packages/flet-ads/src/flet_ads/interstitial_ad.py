import flet as ft
from flet_ads.full_screen_ad import FullScreenAd

__all__ = ["InterstitialAd"]


@ft.control("InterstitialAd")
class InterstitialAd(FullScreenAd):
    """
    A full-screen ad for natural pauses in an app, such as between two game levels.

    ```python
    ad = fta.InterstitialAd(
        unit_id="ca-app-pub-3940256099942544/1033173712",
        on_close=lambda e: start_next_level(),
    )


    async def level_completed():
        await ad.show()
        await ad.load()  # for the end of the next level
    ```

    Example: Test IDs
        AdMob [provides](https://developers.google.com/admob/flutter/interstitial#always_test_with_test_ads)
        unit IDs for testing purposes. Set :attr:`~flet_ads.BaseAd.unit_id`
        to the appropriate value based on the platform you're testing on:

        - Android: `"ca-app-pub-3940256099942544/1033173712"`
        - iOS: `"ca-app-pub-3940256099942544/4411468910"`

        Remember to replace them in production.
    """  # noqa: E501
