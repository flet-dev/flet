from dataclasses import dataclass, field
from typing import Optional

import flet as ft
from flet_ads.types import AdErrorEvent, AdLoadEvent, AdRequest, PaidAdEvent

__all__ = ["BaseAd"]


def ensure_mobile(control: ft.BaseControl):
    """
    Check that a control runs on a platform Google Mobile Ads supports.

    Args:
        control: The ad control or service, already added to a page.

    Raises:
        FletUnsupportedPlatformException: If the app runs on the web, or on a
            platform other than Android and iOS.
    """
    if control.page.web or not control.page.platform.is_mobile():
        raise ft.FletUnsupportedPlatformException(
            f"{control.__class__.__name__} is only supported on Android and iOS"
        )


@dataclass(kw_only=True)
class BaseAd(ft.BaseControl):
    """
    Base class for all ad controls and services.

    An ad is requested as soon as it is added to the page. Gather the user's
    consent with :class:`~flet_ads.ConsentManager` before creating one.

    Raises:
        FletUnsupportedPlatformException: When used on a platform other than
            Android and iOS.
    """

    unit_id: str
    """
    The ID of the ad unit to show ads from.

    Use the test IDs given in the docs of each ad type during development. Clicking
    your own live ads can get your AdMob account suspended.
    """

    request: AdRequest = field(default_factory=lambda: AdRequest())
    """
    Targeting information used to fetch an ad.
    """

    on_load: Optional[ft.EventHandler[AdLoadEvent["BaseAd"]]] = None
    """
    Called when an ad is loaded.
    """

    on_error: Optional[ft.EventHandler[AdErrorEvent["BaseAd"]]] = None
    """
    Called when an ad could not be loaded or shown.

    Having no ad to show ("no fill") is reported here too, and is normal in production.
    """

    on_open: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when the ad covers the screen.

    This happens when a full-screen ad is shown, or when the user taps an ad which
    opens an overlay. You may want to pause animations, audio and games here.
    """

    on_close: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when the user returns to the app from an ad that covered the screen.

    Resume here what you paused in :attr:`on_open`.
    """

    on_impression: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when an impression is recorded for the ad.
    """

    on_click: Optional[ft.ControlEventHandler["BaseAd"]] = None
    """
    Called when the ad is clicked.
    """

    on_paid: Optional[ft.EventHandler[PaidAdEvent["BaseAd"]]] = None
    """
    Called when the ad is estimated to have earned money.

    Available only to AdMob accounts with
    [impression-level ad revenue](https://support.google.com/admob/answer/11322405)
    turned on.
    """

    def before_update(self):
        super().before_update()
        ensure_mobile(self)
