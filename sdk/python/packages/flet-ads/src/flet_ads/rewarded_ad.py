from typing import Optional

import flet as ft
from flet_ads.full_screen_ad import FullScreenAd
from flet_ads.types import AdRewardEvent, ServerSideVerificationOptions

__all__ = ["RewardedAd"]


@ft.control("RewardedAd")
class RewardedAd(FullScreenAd):
    """
    A full-screen ad that rewards users for watching it.

    Show it only after the user chose to, for example by pressing a "Watch an ad to
    get 10 coins" button, and give the reward in :attr:`on_reward`.

    Example: Test IDs
        AdMob [provides](https://developers.google.com/admob/flutter/rewarded#always_test_with_test_ads)
        unit IDs for testing purposes. Set :attr:`~flet_ads.BaseAd.unit_id`
        to the appropriate value based on the platform you're testing on:

        - Android: `"ca-app-pub-3940256099942544/5224354917"`
        - iOS: `"ca-app-pub-3940256099942544/1712485313"`

        Remember to replace them in production.
    """  # noqa: E501

    server_side_verification: Optional[ServerSideVerificationOptions] = None
    """
    Data that Google passes to your server to confirm the reward.

    Read when the ad is shown.
    """

    on_reward: Optional[ft.EventHandler[AdRewardEvent["RewardedAd"]]] = None
    """
    Called when the user earned the reward.

    It is not called if the user closes the ad early. On success it usually comes
    before :attr:`~flet_ads.BaseAd.on_close`, but don't rely on the order.
    """
