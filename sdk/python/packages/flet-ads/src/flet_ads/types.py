from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Union

import flet as ft

__all__ = [
    "AdChoicesPlacement",
    "AdErrorEvent",
    "AdLoadEvent",
    "AdManagerAdRequest",
    "AdManagerAppEvent",
    "AdRequest",
    "AdRewardEvent",
    "AdapterState",
    "AdapterStatus",
    "AgeRestrictedTreatment",
    "BannerAdSize",
    "CollapsiblePlacement",
    "ConsentDebugSettings",
    "ConsentRequestParameters",
    "ConsentStatus",
    "DebugGeography",
    "MaxAdContentRating",
    "NativeAdMediaAspectRatio",
    "NativeAdTemplateFontStyle",
    "NativeAdTemplateStyle",
    "NativeAdTemplateTextStyle",
    "NativeAdTemplateType",
    "PaidAdEvent",
    "PrecisionType",
    "PreloadAdFormat",
    "PrivacyOptionsRequirementStatus",
    "RequestConfiguration",
    "ServerSideVerificationOptions",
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


@dataclass
class AdLoadEvent(ft.Event[ft.EventControlType]):
    """
    Event data for loaded ads.
    """

    response_id: Optional[str] = None
    """
    The ID of the ad response.

    Use it to find the ad in the AdMob
    [ad review center](https://support.google.com/admob/answer/3480906), for example to
    block it.
    """

    adapter: Optional[str] = None
    """
    The native class name of the adapter that loaded the ad.

    It tells which ad network served the ad when mediation is used.
    """


@dataclass
class AdErrorEvent(ft.Event[ft.EventControlType]):
    """
    Event data for ads that could not be loaded or shown.

    The `data` property has the full description of the error, including the responses
    of mediation adapters.
    """

    message: str = ""
    """
    What went wrong.
    """

    code: Optional[int] = None
    """
    The error code.

    Its meaning depends on :attr:`domain`, and differs between
    [Android](https://developers.google.com/android/reference/com/google/android/gms/ads/AdRequest#constant-summary)
    and [iOS](https://developers.google.com/admob/ios/api/reference/Enums/GADErrorCode).
    For example, "no fill" is `3` on Android and `1` on iOS.
    """  # noqa: E501

    domain: Optional[str] = None
    """
    The native library the error comes from.
    """


@dataclass
class AdRewardEvent(ft.Event[ft.EventControlType]):
    """
    Event data for rewards earned by watching an ad.
    """

    type: str
    """
    The name of the reward, as set for the ad unit in AdMob.
    """

    amount: ft.Number
    """
    The amount of the reward, as set for the ad unit in AdMob.
    """


@dataclass
class AdManagerAppEvent(ft.Event[ft.EventControlType]):
    """
    Event data for messages that an Ad Manager creative sends to the app.
    """

    event_name: str
    """
    The name of the message.
    """

    info: str
    """
    The content of the message.
    """


@dataclass
class PaidAdEvent(ft.Event[ft.EventControlType]):
    """
    Event data for paid ad events.
    """

    value: float
    """
    The estimated earnings from the ad, in units of :attr:`currency_code`.

    For example, `0.002` with `"USD"` means $0.002.
    """

    precision: PrecisionType
    """
    The precision of the ad value.
    """

    currency_code: str
    """
    The ISO 4217 code of the currency, such as `"USD"`.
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


@ft.value
class AdManagerAdRequest(AdRequest):
    """
    Targeting info for ads served by Google Ad Manager.
    """

    custom_targeting: Optional[dict[str, Union[str, list[str]]]] = None
    """
    [Key-values](https://support.google.com/admanager/answer/188092) defined in Ad
    Manager.

    A key can have one value or several, for example
    `{"section": "sports", "teams": ["lions", "bears"]}`.
    """

    publisher_provided_id: Optional[str] = None
    """
    Your own identifier of the user, in a form that doesn't identify them to Google.
    """


@ft.value
class ServerSideVerificationOptions:
    """
    Data passed to your server when Google confirms a reward to it.

    See [server-side verification](https://developers.google.com/admob/android/ssv).
    """

    user_id: Optional[str] = None
    """
    Your own identifier of the user to reward.
    """

    custom_data: Optional[str] = None
    """
    Any other data your server needs.
    """


class BannerAdSize(Enum):
    """
    Sizes of banner ads.
    """

    BANNER = "banner"
    """A standard banner, 320x50."""

    LARGE_BANNER = "largeBanner"
    """A large banner, 320x100."""

    MEDIUM_RECTANGLE = "mediumRectangle"
    """A medium rectangle, 300x250."""

    FULL_BANNER = "fullBanner"
    """
    A full-size banner for tablets, 468x60.

    Wider than most phones in portrait.
    """

    LEADERBOARD = "leaderboard"
    """
    A leaderboard for tablets, 728x90.

    Wider than phones in portrait.
    """

    ANCHORED_ADAPTIVE = "anchoredAdaptive"
    """
    Fills the width, with a height that Google chooses for the device.

    Recommended for banners that stay at the top or bottom of the page.
    """

    INLINE_ADAPTIVE = "inlineAdaptive"
    """
    Fills the width, with a height that depends on the ad and can be as large as the
    screen, or as :attr:`~flet.LayoutControl.max_height` if it is set.

    Recommended for banners placed in scrollable content.
    """


class CollapsiblePlacement(Enum):
    """
    Where a collapsible banner is placed, which sets the direction it expands in.
    """

    TOP = "top"
    """The banner is at the top of the page and expands downwards."""

    BOTTOM = "bottom"
    """The banner is at the bottom of the page and expands upwards."""


class PreloadAdFormat(Enum):
    """
    Types of ads that can be preloaded.
    """

    INTERSTITIAL = "interstitial"
    """Ads shown by :class:`~flet_ads.InterstitialAd`."""

    REWARDED = "rewarded"
    """Ads shown by :class:`~flet_ads.RewardedAd`."""

    APP_OPEN = "appOpen"
    """Ads shown by :class:`~flet_ads.AppOpenAd`."""


class AdChoicesPlacement(Enum):
    """
    Corners of a native ad that can hold the AdChoices icon.
    """

    TOP_LEFT = "topLeftCorner"
    """The top left corner."""

    TOP_RIGHT = "topRightCorner"
    """The top right corner."""

    BOTTOM_LEFT = "bottomLeftCorner"
    """The bottom left corner."""

    BOTTOM_RIGHT = "bottomRightCorner"
    """The bottom right corner."""


class NativeAdMediaAspectRatio(Enum):
    """
    Aspect ratios of the image or video of a native ad.
    """

    ANY = "any"
    """Any aspect ratio."""

    LANDSCAPE = "landscape"
    """Wider than high."""

    PORTRAIT = "portrait"
    """Higher than wide."""

    SQUARE = "square"
    """Close to a square."""


class NativeAdTemplateType(Enum):
    """
    Templates that render native ads.
    """

    SMALL = "small"
    """A row with the ad's icon, text and button."""

    MEDIUM = "medium"
    """A card that also has the ad's image or video."""


class NativeAdTemplateFontStyle(Enum):
    """
    Font styles of the texts of a native ad.
    """

    NORMAL = "normal"
    """The default font."""

    BOLD = "bold"
    """Bold text."""

    ITALIC = "italic"
    """Italic text."""

    MONOSPACE = "monospace"
    """A fixed-width font."""


@ft.value
class NativeAdTemplateTextStyle:
    """
    Style of one of the texts of a native ad.
    """

    size: Optional[ft.Number] = None
    """
    The font size.
    """

    color: Optional[ft.ColorValue] = None
    """
    The color of the text.
    """

    bgcolor: Optional[ft.ColorValue] = None
    """
    The color behind the text.
    """

    font_style: Optional[NativeAdTemplateFontStyle] = None
    """
    The style of the font.
    """


@ft.value
class NativeAdTemplateStyle:
    """
    The template of a native ad, and its style.

    Anything left unset has the template's default. Theme colors are resolved when the
    ad is requested.
    """

    template_type: NativeAdTemplateType = NativeAdTemplateType.MEDIUM
    """
    The template to use.
    """

    bgcolor: Optional[ft.ColorValue] = None
    """
    The background color of the ad.
    """

    corner_radius: Optional[ft.Number] = None
    """
    The corner radius of the ad's icon and button.

    Note:
        Has an effect only on iOS.
    """

    call_to_action_text_style: Optional[NativeAdTemplateTextStyle] = None
    """
    The style of the button, such as "Install".
    """

    primary_text_style: Optional[NativeAdTemplateTextStyle] = None
    """
    The style of the headline.
    """

    secondary_text_style: Optional[NativeAdTemplateTextStyle] = None
    """
    The style of the second row: the advertiser, store or rating.
    """

    tertiary_text_style: Optional[NativeAdTemplateTextStyle] = None
    """
    The style of the description.
    """


class MaxAdContentRating(Enum):
    """
    Maturity levels of ads.
    """

    G = "G"
    """Suitable for general audiences, including families."""

    PG = "PG"
    """Suitable for most audiences with parental guidance."""

    T = "T"
    """Suitable for teens and older audiences."""

    MA = "MA"
    """Suitable only for mature audiences."""


class AgeRestrictedTreatment(Enum):
    """
    How ads treat users whose age restricts the processing of their data.
    """

    UNSPECIFIED = "unspecified"
    """No age treatment."""

    CHILD = "child"
    """Treat users as children."""

    TEEN = "teen"
    """Treat users as teens."""


@ft.value
class RequestConfiguration:
    """
    Targeting options applied to all ad requests, whatever their unit.

    See :meth:`flet_ads.MobileAds.update_request_configuration`.
    """

    test_device_ids: list[str] = field(default_factory=list)
    """
    Hashed IDs of physical devices that get test ads, even from live ad units.

    The ID of a device is printed to the **native** device log (`adb logcat` on Android,
    Xcode console/Console.app on iOS) when an ad is requested. Simulators and emulators
    are test devices already.
    """

    max_ad_content_rating: Optional[MaxAdContentRating] = None
    """
    The highest maturity level of the ads to show.
    """

    age_restricted_treatment: Optional[AgeRestrictedTreatment] = None
    """
    How to treat users whose age restricts the processing of their data.

    By setting it you certify that it is accurate. Ask your legal counsel which value
    applies to your app; see
    [Google's docs](https://developers.google.com/admob/flutter/targeting#set_the_age_treatment).
    """


class AdapterState(Enum):
    """
    States of a mediation adapter.
    """

    NOT_READY = "notReady"
    """The adapter is not initialized, or its library is not part of the app."""

    READY = "ready"
    """The adapter can serve ads."""


@dataclass
class AdapterStatus:
    """
    The status of a mediation adapter.
    """

    state: AdapterState
    """
    Whether the adapter can serve ads.
    """

    description: str
    """
    More details about the state.
    """

    latency: float
    """
    How long the adapter took to initialize, in seconds.
    """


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
