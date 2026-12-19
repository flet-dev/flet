from dataclasses import dataclass

import flet as ft
from flet_ads.base_ad import BaseAd

__all__ = ["FullScreenAd"]


@dataclass(kw_only=True)
class FullScreenAd(ft.Service, BaseAd):
    """
    Base class for ads that cover the whole screen.

    The first ad is loaded automatically. Wait for
    :attr:`~flet_ads.BaseAd.on_load`, then call :meth:`show`. A loaded ad can be shown
    only once: call :meth:`load` to get the next one, for example in
    :attr:`~flet_ads.BaseAd.on_close`.

    Only one full-screen ad is shown at a time, whatever its type.
    """

    immersive_mode: bool = False
    """
    Whether to hide the system bars while the ad is shown.

    Note:
        Has an effect only on Android.
    """

    async def load(self):
        """
        Load the next ad.

        Returns without waiting for the ad: the outcome is reported by
        :attr:`~flet_ads.BaseAd.on_load` or :attr:`~flet_ads.BaseAd.on_error`. Does
        nothing if an ad is already loading, or is loaded and still valid.

        Avoid calling it directly from :attr:`~flet_ads.BaseAd.on_error`: when there is
        no ad to show or no network, this repeats the request in a loop.
        """
        await self._invoke_method("load")

    async def show(self):
        """
        Show the loaded ad over the app.

        Returns once the ad is presented, not when it is closed: use
        :attr:`~flet_ads.BaseAd.on_close` for that.

        Raises:
            RuntimeError: If no ad is loaded, the loaded ad has expired, or another
                full-screen ad is being shown.
        """
        await self._invoke_method("show")
