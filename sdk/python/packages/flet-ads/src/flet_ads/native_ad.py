from dataclasses import field
from typing import Optional

import flet as ft
from flet_ads.base_ad import BaseAd
from flet_ads.types import (
    AdChoicesPlacement,
    NativeAdMediaAspectRatio,
    NativeAdTemplateStyle,
)

__all__ = ["NativeAd"]


@ft.control("NativeAd")
class NativeAd(ft.LayoutControl, BaseAd):
    """
    An ad rendered with one of Google's templates, whose colors and fonts you can match
    to your app.

    The size follows :attr:`flet_ads.NativeAdTemplateStyle.template_type`, unless
    :attr:`~flet.LayoutControl.width` or :attr:`~flet.LayoutControl.height` is set. On
    iOS, the height grows with the width, and a smaller height than the default one can
    cut off parts of the ad. The ad takes no space if it can't be loaded.

    Changing any property other than the layout ones replaces the ad with a new one.

    Example: Test IDs
        AdMob [provides](https://developers.google.com/admob/flutter/native/templates#always_test_with_test_ads)
        unit IDs for testing purposes. Set :attr:`~flet_ads.BaseAd.unit_id` to the
        appropriate value based on the platform you're testing on:

        - Android: `"ca-app-pub-3940256099942544/2247696110"`
        - iOS: `"ca-app-pub-3940256099942544/3986624511"`

        Remember to replace them in production.
    """  # noqa: E501

    template_style: NativeAdTemplateStyle = field(
        default_factory=lambda: NativeAdTemplateStyle()
    )
    """
    The template that renders the ad, and its style.
    """

    ad_choices_placement: Optional[AdChoicesPlacement] = None
    """
    The corner that holds the AdChoices icon.

    If `None`, Google chooses it: usually the top right one.
    """

    media_aspect_ratio: Optional[NativeAdMediaAspectRatio] = None
    """
    The preferred aspect ratio of the ad's image or video.
    """

    start_muted: bool = True
    """
    Whether video ads start without sound.
    """

    on_will_dismiss: Optional[ft.ControlEventHandler["NativeAd"]] = None
    """
    Called just before :attr:`~flet_ads.BaseAd.on_close`, while the ad still covers the
    screen.

    Note:
        Called only on iOS.
    """
