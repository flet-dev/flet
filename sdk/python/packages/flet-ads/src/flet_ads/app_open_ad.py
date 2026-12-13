from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.base_ad import BaseAd
from flet_ads.types import PaidAdEvent

__all__ = ["AppOpenAd"]


@ft.control("AppOpenAd")
class AppOpenAd(ft.Service, BaseAd):
    """Displays an app-open ad when the app returns from the background.

    The service caches ads for at most four hours, as required by Google's
    guidance. Keep app-open ads limited to natural app launch/resume moments;
    they must not obscure another ad or interrupt active app content.

    Google test unit IDs:

    - Android: ``ca-app-pub-3940256099942544/9257395921``
    - iOS: ``ca-app-pub-3940256099942544/5575463023``
    """

    show_on_foreground: bool = True
    """Automatically show a loaded ad after a background-to-foreground transition."""

    on_foreground: ft.ControlEventHandler["AppOpenAd"] | None = None
    """Called when Google reports that the app has entered the foreground."""

    on_paid: Optional[ft.ControlEventHandler[PaidAdEvent["AppOpenAd"]]] = None
    """Called when this ad is estimated to have earned money."""

    immersive_mode: bool = False
    """Hide system bars while the ad is shown (Android only)."""

    async def show(self):
        """Show a loaded app-open ad explicitly; wait for :attr:`BaseAd.on_load`."""
        # Desktop test mode: simulated ad instead of the native SDK.
        if self._is_sim():
            return await _dt.show_fullscreen(self, "app_open")
        await self._invoke_method("show")

    def _sim_created(self):
        # Desktop test mode: load + simulated "foreground" events.
        super()._sim_created()
        _dt.hook_app_open_foreground(self)
