from dataclasses import dataclass, field
from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.types import AdRequest


@dataclass(kw_only=True)
class BaseAd(_dt.DesktopSimMixin, ft.BaseControl):
    """
    Base class for all Ad controls.

    This class defines shared ad request and lifecycle event properties for
    concrete ad controls/services.

    Raises:
        FletUnsupportedPlatformException: When using this control on a web
            and/or non-mobile platform.
    """

    unit_id: str
    """
    Ad unit ID for this ad.
    """

    request: AdRequest = field(default_factory=lambda: AdRequest())
    """
    Targeting information used to fetch an Ad.
    """

    on_load: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when this ad is loaded successfully.
    """

    on_error: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when an ad request failed.

    Event handler argument :attr:`~flet.Event.data` property
    contains information about the error.
    """

    on_open: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when this ad opens up.

    A full screen view/overlay is presented in response to the user clicking
    on an ad. You may want to pause animations and time sensitive
    interactions.
    """

    on_close: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when the full screen view has been closed. You should restart
    anything paused while handling :attr:`~flet_ads.BaseAd.on_open`.
    """

    on_impression: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when an impression occurs on this ad.
    """

    on_click: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when this ad is clicked.
    """

    def before_update(self):
        super().before_update()
        if self._is_sim():  # desktop test mode
            return
        if self.page.web or not self.page.platform.is_mobile():
            raise ft.FletUnsupportedPlatformException(
                f"{self.__class__.__name__} is only supported on "
                f"Mobile (Android and iOS)"
            )

    def _sim_created(self):
        # Desktop test mode: start the simulated load of a service ad.
        _dt.start_load(self)
