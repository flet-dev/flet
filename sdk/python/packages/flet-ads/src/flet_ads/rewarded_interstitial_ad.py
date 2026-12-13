from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.base_ad import BaseAd
from flet_ads.reward_event import RewardEvent
from flet_ads.types import PaidAdEvent, ServerSideVerification

__all__ = ["RewardedInterstitialAd"]


@ft.control("RewardedInterstitialAd")
class RewardedInterstitialAd(ft.Service, BaseAd):
    """Displays a rewarded interstitial ad at an appropriate transition.

    Before calling :meth:`show`, present an introduction that clearly states
    the reward and gives the user a clear, unobstructed option to skip. The
    reward is granted only through :attr:`on_reward` when Google reports it
    earned.

    Google test unit IDs:

    - Android: ``ca-app-pub-3940256099942544/5354046379``
    - iOS: ``ca-app-pub-3940256099942544/6978759866``
    """

    on_reward: Optional[
        ft.ControlEventHandler[RewardEvent["RewardedInterstitialAd"]]
    ] = None
    """Called when the user earns the configured reward."""

    on_paid: Optional[ft.ControlEventHandler[PaidAdEvent["RewardedInterstitialAd"]]] = (
        None
    )
    """Called when this ad is estimated to have earned money."""

    immersive_mode: bool = False
    """Hide system bars while the ad is shown (Android only)."""

    server_side_verification: Optional[ServerSideVerification] = None
    """Options for server-side reward verification."""

    async def show(self):
        """Show the loaded ad after the required reward/skip introduction."""
        # Desktop test mode: simulated ad instead of the native SDK.
        if self._is_sim():
            return await _dt.show_fullscreen(self, "rewarded_interstitial")
        await self._invoke_method("show")
