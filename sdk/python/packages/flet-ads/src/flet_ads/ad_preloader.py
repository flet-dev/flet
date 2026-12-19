from dataclasses import field
from typing import Annotated, Optional

import flet as ft
from flet.utils.validation import V
from flet_ads.base_ad import BaseAd
from flet_ads.types import AdRewardEvent, PreloadAdFormat

__all__ = ["AdPreloader"]


@ft.control("AdPreloader")
class AdPreloader(ft.Service, BaseAd):
    """
    Keeps several full-screen ads of one ad unit loaded, ready to be shown at any time.

    The Google Mobile Ads SDK replaces shown and expired ads, and retries failed
    requests, by itself. Use it instead of :class:`~flet_ads.InterstitialAd`,
    :class:`~flet_ads.RewardedAd` or :class:`~flet_ads.AppOpenAd` when ads are shown
    often or at short notice.

    :attr:`~flet_ads.BaseAd.on_load` is called each time an ad is added to the buffer.

    Note:
        Test unit IDs are listed in the docs of the ad type set in :attr:`ad_format`.
    """

    ad_format: PreloadAdFormat = field(kw_only=True)
    """
    The type of ads to preload. Must be the type of the ad unit.
    """

    buffer_size: Annotated[
        int,
        V.ge(1),
    ] = 2
    """
    The number of ads to keep loaded.

    Raises:
        ValueError: If it is not greater than or equal to `1`.
    """

    immersive_mode: bool = False
    """
    Whether to hide the system bars while an ad is shown.

    Note:
        Has an effect only on Android.
    """

    on_exhausted: Optional[ft.ControlEventHandler["AdPreloader"]] = None
    """
    Called when the last loaded ad was used and no other one is ready yet.
    """

    on_reward: Optional[ft.EventHandler[AdRewardEvent["AdPreloader"]]] = None
    """
    Called when the user earned the reward of an ad.

    Applies only to :attr:`flet_ads.PreloadAdFormat.REWARDED`.
    """

    async def get_available_count(self) -> int:
        """
        Get the number of ads that are ready to be shown.

        Returns:
            The number of loaded ads, up to :attr:`buffer_size`.
        """
        return await self._invoke_method("get_available_count")

    async def show(self):
        """
        Show one of the loaded ads over the app.

        Returns once the ad is presented, not when it is closed: use
        :attr:`~flet_ads.BaseAd.on_close` for that.

        Raises:
            RuntimeError: If no ad is loaded, or another full-screen ad is being shown.
        """
        await self._invoke_method("show")
