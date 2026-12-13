from typing import Optional

import flet as ft
from flet_ads.banner_ad import BannerAd
from flet_ads.types import NativeAdOptions, NativeAdTemplateStyle

__all__ = ["NativeAd"]


@ft.control("NativeAd")
class NativeAd(BannerAd):
    """
    Renders a native ad.
    """

    factory_id: Optional[str] = None
    """
    An identifier for the native factory registered by the app on Android and
    iOS. It must match the factory ID registered with the Google Mobile Ads
    plugin. See the NativeAd documentation for platform setup requirements.

    Raises:
        ValueError: Unless exactly one of `factory_id` and `template_style` is set.
    """

    template_style: Optional[NativeAdTemplateStyle] = None
    """
    A style for the native ad template.

    Raises:
        ValueError: Unless exactly one of :attr:`factory_id` and
            `template_style` is set.
    """

    options: Optional[NativeAdOptions] = None
    """Native ad request options."""

    def init(self):
        super().init()
        if (self.factory_id is None) == (self.template_style is None):
            raise ValueError("Set exactly one of factory_id or template_style")
