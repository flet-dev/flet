from dataclasses import field
from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.base_ad import BaseAd
from flet_ads.types import (
    AdManagerAdRequest,
    AdManagerBannerSize,
    AppEvent,
    PaidAdEvent,
)


@ft.control("AdManagerBannerAd")
class AdManagerBannerAd(ft.LayoutControl, BaseAd):
    """Google Ad Manager banner."""

    def __new__(cls, *args, **kwargs):
        # Desktop test mode: on a computer return a test banner.
        if _dt.should_replace_banner():
            return _dt.create_desktop_banner(cls.__name__, kwargs)
        return super().__new__(cls)

    request: AdManagerAdRequest = field(default_factory=lambda: AdManagerAdRequest())
    sizes: list[AdManagerBannerSize] = field(
        default_factory=lambda: [AdManagerBannerSize(320, 50)]
    )
    """Accepted sizes. Ignored when `fluid` is `True`."""

    fluid: bool = False
    """Use a fluid banner whose height follows the creative. Set `width`."""

    on_app_event: Optional[ft.ControlEventHandler[AppEvent["AdManagerBannerAd"]]] = None
    on_paid: Optional[ft.ControlEventHandler[PaidAdEvent["AdManagerBannerAd"]]] = None


@ft.control("AdManagerInterstitialAd")
class AdManagerInterstitialAd(ft.Service, BaseAd):
    """Google Ad Manager interstitial. Each instance can be shown once."""

    request: AdManagerAdRequest = field(default_factory=lambda: AdManagerAdRequest())
    immersive_mode: bool = False
    on_app_event: Optional[
        ft.ControlEventHandler[AppEvent["AdManagerInterstitialAd"]]
    ] = None
    on_paid: Optional[
        ft.ControlEventHandler[PaidAdEvent["AdManagerInterstitialAd"]]
    ] = None

    async def show(self):
        """Show the loaded ad."""
        # Desktop test mode: simulated ad instead of the native SDK.
        if self._is_sim():
            return await _dt.show_fullscreen(self, "interstitial")
        await self._invoke_method("show")
