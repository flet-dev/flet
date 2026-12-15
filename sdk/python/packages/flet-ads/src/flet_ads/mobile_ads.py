import flet as ft
from flet_ads.base_ad import ensure_mobile
from flet_ads.types import (
    AdapterState,
    AdapterStatus,
    AgeRestrictedTreatment,
    MaxAdContentRating,
    RequestConfiguration,
)

__all__ = ["MobileAds"]


@ft.control("MobileAds")
class MobileAds(ft.Service):
    """
    Settings and diagnostics of the Google Mobile Ads SDK that apply to all ads.

    ```python
    await fta.MobileAds().update_request_configuration(
        fta.RequestConfiguration(
            test_device_ids=["33BE2250B43518CCDA7DE426D04EE231"],
            max_ad_content_rating=fta.MaxAdContentRating.PG,
        )
    )
    ```

    Raises:
        FletUnsupportedPlatformException: When used on a platform other than
            Android and iOS.
    """

    def before_update(self):
        super().before_update()
        ensure_mobile(self)

    async def update_request_configuration(self, configuration: RequestConfiguration):
        """
        Set the targeting options of all ad requests.

        Ads that are already loaded or loading are not affected, so call it before
        creating the first ad.

        Args:
            configuration: The new options. They replace the previous ones.
        """
        await self._invoke_method(
            "update_request_configuration", {"configuration": configuration}
        )

    async def get_request_configuration(self) -> RequestConfiguration:
        """
        Get the targeting options of all ad requests.

        Returns:
            The options in effect.
        """
        config = await self._invoke_method("get_request_configuration")
        rating = config["max_ad_content_rating"]
        treatment = config["age_restricted_treatment"]
        return RequestConfiguration(
            test_device_ids=config["test_device_ids"],
            max_ad_content_rating=MaxAdContentRating(rating) if rating else None,
            age_restricted_treatment=(
                AgeRestrictedTreatment(treatment) if treatment else None
            ),
        )

    async def get_adapter_statuses(self) -> dict[str, AdapterStatus]:
        """
        Get the state of the SDK and of its mediation adapters.

        Waits for the SDK to finish initializing.

        Returns:
            The status of each adapter, by its native class name.
        """
        statuses = await self._invoke_method("get_adapter_statuses")
        return {
            name: AdapterStatus(
                state=AdapterState(status["state"]),
                description=status["description"],
                latency=status["latency"],
            )
            for name, status in statuses.items()
        }

    async def get_version(self) -> str:
        """
        Get the version of the native Google Mobile Ads SDK.

        Returns:
            The version, for example `"25.5.0"`. It differs between Android and iOS.
        """
        return await self._invoke_method("get_version")

    async def set_muted(self, muted: bool):
        """
        Mute or unmute the sound of all video ads.

        Muting reduces the number of eligible ads, and so revenue. Use it only when the
        app itself is muted.

        Args:
            muted: Whether to mute the ads.
        """
        await self._invoke_method("set_muted", {"muted": muted})

    async def set_volume(self, volume: ft.Number):
        """
        Set the volume of all video ads, relative to the device's volume.

        Use it to follow a volume setting of the app itself.

        Args:
            volume: The volume, from `0.0` (silent) to `1.0` (the device's volume).

        Raises:
            ValueError: If `volume` is not between `0.0` and `1.0`, inclusive.
        """
        if not 0.0 <= volume <= 1.0:
            raise ValueError("volume must be between 0.0 and 1.0, inclusive")
        await self._invoke_method("set_volume", {"volume": volume})

    async def open_ad_inspector(self):
        """
        Open the [ad inspector](https://developers.google.com/admob/flutter/ad-inspector),
        an overlay that shows the requests and responses of each ad unit.

        Returns when the user closes it. It opens only on test devices: simulators,
        emulators, and those in :attr:`flet_ads.RequestConfiguration.test_device_ids`.

        Raises:
            RuntimeError: If it can't be opened.
        """  # noqa: E501
        await self._invoke_method("open_ad_inspector")

    async def open_debug_menu(self, unit_id: str):
        """
        Open the debug menu of a Google Ad Manager ad unit, to troubleshoot its line
        items and creatives.

        Args:
            unit_id: The ID of the Ad Manager ad unit.
        """
        await self._invoke_method("open_debug_menu", {"unit_id": unit_id})
