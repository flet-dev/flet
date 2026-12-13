from typing import Optional

import flet as ft
from flet_ads import desktop_test as _dt
from flet_ads.types import AgeRestrictedTreatment, MaxAdContentRating

__all__ = ["RequestConfiguration"]


@ft.control("RequestConfiguration")
class RequestConfiguration(_dt.DesktopSimMixin, ft.Service):
    """Configures global Google Mobile Ads request targeting.

    Add this service to ``page.services`` and await :meth:`apply` before
    creating or loading any ad services. Google applies these settings
    globally, so configure them once near application startup.

    ``age_restricted_treatment`` is Google's current setting for age-related
    treatment, including child-directed treatment. Select it only when the
    setting accurately reflects your app and audience.
    """

    test_device_ids: Optional[list[str]] = None
    """Hashed device IDs to enable test ads on physical test devices."""

    max_ad_content_rating: Optional[MaxAdContentRating] = None
    """Maximum ad content rating: G, PG, T, or MA."""

    age_restricted_treatment: Optional[AgeRestrictedTreatment] = None
    """Age treatment: unspecified, child, or teen."""

    async def apply(self):
        """Apply settings globally; await before any ad request is made."""
        if self._is_sim():  # desktop test mode
            return
        await self._invoke_method("apply")
