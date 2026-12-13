from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

import flet as ft

__all__ = [
    "AdRequest",
    "ConsentDebugSettings",
    "ConsentRequestParameters",
    "ConsentStatus",
    "DebugGeography",
    "AgeRestrictedTreatment",
    "MaxAdContentRating",
    "NativeAdTemplateStyle",
    "NativeAdTemplateTextStyle",
    "NativeAdTemplateType",
    "NativeTemplateFontStyle",
    "PaidAdEvent",
    "PrecisionType",
    "PrivacyOptionsRequirementStatus",
]


class PrecisionType(Enum):
    """Describes how accurately a paid ad value is reported."""

    UNKNOWN = "unknown"
    """An ad value with unknown precision."""

    ESTIMATED = "estimated"
    """An ad value estimated from aggregated data."""

    PUBLISHER_PROVIDED = "publisherProvided"
    """A publisher-provided ad value, such as manual CPMs in a mediation group."""

    PRECISE = "precise"
    """The precise value paid for this ad."""


class AgeRestrictedTreatment(Enum):
    """Age treatment applied to all ad requests by Google Mobile Ads."""

    UNSPECIFIED = "unspecified"
    CHILD = "child"
    TEEN = "teen"


class MaxAdContentRating(Enum):
    """Maximum content rating allowed for ads across the application."""

    G = "G"
    PG = "PG"
    T = "T"
    MA = "MA"


@dataclass
class PaidAdEvent(ft.Event[ft.EventControlType]):
    """
    Event data for paid ad events.
    """

    value: float
    """
    The monetary value of the ad in the currency specified by
    :attr:`currency_code` (not in micros).

    The Google Mobile Ads SDK reports this value in micros; Flet converts it
    to currency units before creating this event.
    """

    precision: PrecisionType
    """
    The precision of the ad value.
    """

    currency_code: str
    """
    The currency code of the ad value.
    """


@ft.value
class AdRequest:
    """
    Targeting info per the AdMob API.

    This class's properties mirror the native AdRequest API. See for example:
    [AdRequest.Builder for Android](https://developers.google.com/android/reference/com/google/android/gms/ads/AdRequest.Builder).
    """

    keywords: Optional[list[str]] = None
    """
    Words or phrases describing the current user activity.
    """

    content_url: Optional[str] = None
    """
    URL string for a webpage whose content matches the app’s primary content.

    This webpage content is used for targeting and brand safety purposes.
    """

    neighboring_content_urls: Optional[list[str]] = None
    """
    URLs representing web content near an ad.
    """

    non_personalized_ads: Optional[bool] = None
    """
    Non-personalized ads are ads that are not based on a user’s past behavior.

    For more information: https://support.google.com/admob/answer/7676680?hl=en
    """

    http_timeout: Optional[int] = None
    """
    A custom timeout (in milliseconds) for HTTPS calls during an ad request.

    Note:
        This is only supported in Android. (ignored on iOS)
    """

    extras: Optional[dict[str, str]] = None
    """
    Extras to pass to the AdMob adapter.
    """

    mediation_extras: Optional[list["MediationExtras"]] = None
    """Network-specific extras for mediation adapters."""


class NativeAdTemplateType(Enum):
    SMALL = "small"
    MEDIUM = "medium"


class NativeTemplateFontStyle(Enum):
    NORMAL = "normal"
    BOLD = "bold"
    ITALIC = "italic"
    MONOSPACE = "monospace"


@ft.value
class NativeAdTemplateTextStyle:
    size: Optional[ft.Number] = None
    text_color: Optional[ft.ColorValue] = None
    bgcolor: Optional[ft.ColorValue] = None
    style: Optional[NativeTemplateFontStyle] = None


@ft.value
class NativeAdTemplateStyle:
    template_type: NativeAdTemplateType = NativeAdTemplateType.MEDIUM
    main_bgcolor: Optional[ft.ColorValue] = None
    corner_radius: Optional[ft.Number] = None
    call_to_action_text_style: Optional[NativeAdTemplateTextStyle] = None
    primary_text_style: Optional[NativeAdTemplateTextStyle] = None
    secondary_text_style: Optional[NativeAdTemplateTextStyle] = None
    tertiary_text_style: Optional[NativeAdTemplateTextStyle] = None


class ConsentStatus(Enum):
    """
    The state of the consent-gathering process, as reported by the
    User Messaging Platform (UMP).

    Note:
        This describes whether a consent decision has been *collected* — not
        what the user chose. It is never "granted" versus "denied": the user's
        actual selections live in the IAB TCF consent string, which the ads SDK reads
        automatically. Use :meth:`flet_ads.ConsentManager.can_request_ads` to decide
        whether to request ads.
    """

    NOT_REQUIRED = "notRequired"
    """Consent is not required (e.g. the user is outside a regulated region)."""

    OBTAINED = "obtained"
    """
    A consent decision has been collected.

    Set once the user completes the form — whether they consented, declined
    ("Do not consent"), or saved custom choices. This does **not** imply that
    consent was granted.
    """

    REQUIRED = "required"
    """Consent is required but has not yet been collected."""

    UNKNOWN = "unknown"
    """Consent status is unknown."""


class PrivacyOptionsRequirementStatus(Enum):
    """
    Whether your app must show a privacy options entry point: a persistent
    control (for example, a button in a settings menu) that lets the user
    change or withdraw their consent at any time after their initial choice.

    Note:
        Some regulations (e.g. GDPR) require this ongoing entry point.
        When the user triggers it, call
        :meth:`flet_ads.ConsentManager.show_privacy_options_form`.
    """

    NOT_REQUIRED = "notRequired"
    """A privacy options entry point is not required."""

    REQUIRED = "required"
    """A privacy options entry point must be shown."""

    UNKNOWN = "unknown"
    """
    The requirement status is unknown — for example, before
    :meth:`flet_ads.ConsentManager.request_consent_info_update` completes.
    """


class DebugGeography(Enum):
    """
    Debug geography values used to test consent flows.

    Note:
        These only take effect on devices registered as test devices through
        :attr:`flet_ads.ConsentDebugSettings.test_identifiers`.
    """

    DISABLED = "disabled"
    """Debug geography disabled."""

    EEA = "eea"
    """Geography appears as in the EEA (European Economic Area) for debug devices."""

    REGULATED_US_STATE = "regulatedUsState"
    """Geography appears as in a regulated US State for debug devices."""

    OTHER = "other"
    """Geography appears as in a region with no regulation in force."""


@ft.value
class ConsentDebugSettings:
    """
    Debug settings to hardcode in consent requests, useful for testing the
    consent flow during development.
    """

    debug_geography: Optional[DebugGeography] = None
    """
    The geography to simulate when gathering consent on test devices.
    """

    test_identifiers: Optional[list[str]] = None
    """
    A list of device identifiers for which debug features
    (such as :attr:`debug_geography`) are enabled.

    Note:
        Simulators and emulators are automatically registered as test devices,
        so this is only needed for physical devices.

        A physical device's hashed ID is printed to the **native** device log
        (Xcode console/Console.app on iOS, `adb logcat` on Android)
        the first time a consent request is made from it.
    """


@ft.value
class ConsentRequestParameters:
    """
    Parameters sent when updating the user's consent information.
    """

    tag_for_under_age_of_consent: Optional[bool] = None
    """
    Whether the user is tagged as being under the age of consent.

    `False` means users are not under the age of consent.

    Warning:
        When `True`, the consent form is not shown, as users under the age of
        consent cannot be asked to provide consent.
    """

    consent_debug_settings: Optional[ConsentDebugSettings] = None
    """
    Debug settings to hardcode in test requests.
    """


class BannerAdSize(Enum):
    """Fixed banner sizes."""

    BANNER = "banner"
    LARGE_BANNER = "large_banner"
    MEDIUM_RECTANGLE = "medium_rectangle"
    FULL_BANNER = "full_banner"
    LEADERBOARD = "leaderboard"


@ft.value
class ServerSideVerification:
    """Data passed to the rewarded ad server-side verification callback."""

    user_id: Optional[str] = None
    custom_data: Optional[str] = None


class AdChoicesPlacement(Enum):
    """Corner that holds the AdChoices icon."""

    TOP_RIGHT = "topRightCorner"
    TOP_LEFT = "topLeftCorner"
    BOTTOM_RIGHT = "bottomRightCorner"
    BOTTOM_LEFT = "bottomLeftCorner"


class MediaAspectRatio(Enum):
    """Preferred native media aspect ratio."""

    ANY = "any"
    LANDSCAPE = "landscape"
    PORTRAIT = "portrait"
    SQUARE = "square"


@ft.value
class VideoOptions:
    """Native video ad options."""

    start_muted: Optional[bool] = None
    custom_controls_requested: Optional[bool] = None
    click_to_expand_requested: Optional[bool] = None


@ft.value
class NativeAdOptions:
    """Native ad request options."""

    ad_choices_placement: Optional[AdChoicesPlacement] = None
    media_aspect_ratio: Optional[MediaAspectRatio] = None
    video_options: Optional[VideoOptions] = None
    request_multiple_images: Optional[bool] = None


@ft.value
class MediationExtras:
    """
    Extras for a mediation adapter. The native classes named here must be
    provided by the app or the adapter.
    """

    android_class_name: str
    ios_class_name: str
    extras: dict[str, Any] = field(default_factory=dict)


@ft.value
class AdManagerAdRequest(AdRequest):
    """Ad Manager request."""

    custom_targeting: Optional[dict[str, str]] = None
    custom_targeting_lists: Optional[dict[str, list[str]]] = None
    publisher_provided_id: Optional[str] = None


@ft.value
class AdManagerBannerSize:
    """A banner size in logical pixels."""

    width: int
    height: int


@dataclass
class AppEvent(ft.Event[ft.EventControlType]):
    """An Ad Manager app event."""

    name: str
    info: str


class CollapsiblePlacement(Enum):
    """Edge a collapsible banner is anchored to."""

    TOP = "top"
    BOTTOM = "bottom"


class PreloadAdFormat(Enum):
    """Formats that support preloading."""

    INTERSTITIAL = "interstitial"
    REWARDED = "rewarded"
    APP_OPEN = "app_open"
