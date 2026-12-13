from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.types import AdRequest, PreloadAdFormat


@ft.control("AdPreloader")
class AdPreloader(_dt.DesktopSimMixin, ft.Service):
    """
    Preloads interstitial, rewarded and app open ads, then shows them.

    Event data of `on_preloaded`, `on_exhausted` and `on_error` includes
    `preload_id`.
    """

    on_preloaded: Optional[ft.ControlEventHandler["AdPreloader"]] = None
    on_exhausted: Optional[ft.ControlEventHandler["AdPreloader"]] = None
    on_error: Optional[ft.ControlEventHandler["AdPreloader"]] = None
    on_open: Optional[ft.ControlEventHandler["AdPreloader"]] = None
    on_close: Optional[ft.ControlEventHandler["AdPreloader"]] = None
    on_reward: Optional[ft.ControlEventHandler["AdPreloader"]] = None
    on_paid: Optional[ft.ControlEventHandler["AdPreloader"]] = None

    async def start(
        self,
        preload_id: str,
        ad_format: PreloadAdFormat,
        unit_id: str,
        buffer_size: int = 2,
        request: Optional[AdRequest] = None,
    ):
        """Start preloading under `preload_id`."""
        if self._is_sim():  # desktop test mode
            return await self._sim().start(preload_id, ad_format, unit_id, buffer_size)
        await self._invoke_method(
            "start",
            {
                "preload_id": preload_id,
                "format": ad_format.value,
                "unit_id": unit_id,
                "buffer_size": buffer_size,
                "request": request,
            },
        )

    async def count(self, preload_id: str, ad_format: PreloadAdFormat) -> int:
        """Return the number of ads ready."""
        if self._is_sim():  # desktop test mode
            return await self._sim().count(preload_id, ad_format)
        return await self._invoke_method(
            "count", {"preload_id": preload_id, "format": ad_format.value}
        )

    async def show(self, preload_id: str, ad_format: PreloadAdFormat):
        """Show the next preloaded ad."""
        if self._is_sim():  # desktop test mode
            return await self._sim().show(preload_id, ad_format)
        await self._invoke_method(
            "show", {"preload_id": preload_id, "format": ad_format.value}
        )

    async def destroy(self, preload_id: str, ad_format: PreloadAdFormat):
        """Stop preloading and discard buffered ads."""
        if self._is_sim():  # desktop test mode
            return await self._sim().destroy(preload_id, ad_format)
        await self._invoke_method(
            "destroy", {"preload_id": preload_id, "format": ad_format.value}
        )

    def _sim(self):
        # Desktop test mode: Python implementation of the preloader.
        if getattr(self, "_sim_impl", None) is None:
            self._sim_impl = _dt.PreloaderSim(self)
        return self._sim_impl
