from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.base_ad import BaseAd
from flet_ads.reward_event import RewardEvent
from flet_ads.types import PaidAdEvent, ServerSideVerification

__all__ = ["RewardedAd"]


@ft.control("RewardedAd")
class RewardedAd(ft.Service, BaseAd):
    """Displays an opt-in rewarded ad.

    Call :meth:`show` only after the user chooses to watch the ad. Grant the
    in-app reward in :attr:`on_reward`, which fires only when Google reports
    that the user earned it.

    Google test unit IDs:

    - Android: ``ca-app-pub-3940256099942544/5224354917``
    - iOS: ``ca-app-pub-3940256099942544/1712485313``
    """

    on_reward: Optional[ft.ControlEventHandler[RewardEvent["RewardedAd"]]] = None
    """Called when the user earns the configured reward."""

    on_paid: Optional[ft.ControlEventHandler[PaidAdEvent["RewardedAd"]]] = None
    """Called when this ad is estimated to have earned money."""

    immersive_mode: bool = False
    """Hide system bars while the ad is shown (Android only)."""

    server_side_verification: Optional[ServerSideVerification] = None
    """Options for server-side reward verification."""

    async def show(self):
        """Show the loaded ad after the user explicitly opts in.

        Wait for :attr:`BaseAd.on_load` before calling this method. Grant the
        reward only from :attr:`on_reward`.
        """
        # Desktop test mode: simulated ad instead of the native SDK.
        if self._is_sim():
            return await _dt.show_fullscreen(self, "rewarded")
        await self._invoke_method("show")
