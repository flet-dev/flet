from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

import flet as ft

if TYPE_CHECKING:
    from flet_webview.webview import WebView  # noqa

__all__ = [
    "JavaScriptMode",
    "LogLevelSeverity",
    "RequestMethod",
    "WebViewConsoleMessageEvent",
    "WebViewCookie",
    "WebViewJavaScriptEvent",
    "WebViewScrollEvent",
]


class RequestMethod(Enum):
    """Defines the supported HTTP methods for loading a page in a `WebView`."""

    GET = "get"
    """HTTP GET method."""

    POST = "post"
    """HTTP POST method."""


class LogLevelSeverity(Enum):
    """Represents the severity of a JavaScript log message."""

    ERROR = "error"
    """
    Indicates an error message was logged via an "error" event of the
    `console.error` method.
    """

    WARNING = "warning"
    """Indicates a warning message was logged using the `console.warning` method."""

    DEBUG = "debug"
    """Indicates a debug message was logged using the `console.debug` method."""

    INFO = "info"
    """Indicates an informational message was logged using the `console.info` method."""

    LOG = "log"
    """Indicates a log message was logged using the `console.log` method."""


class JavaScriptMode(Enum):
    """Defines the state of JavaScript support in the `WebView`."""

    UNRESTRICTED = "unrestricted"
    """JavaScript execution is unrestricted."""

    DISABLED = "disabled"
    """JavaScript execution is disabled."""


@dataclass
class WebViewCookie:
    """A cookie returned by :meth:`flet_webview.WebView.get_cookies`."""

    name: str
    """The name of the cookie."""

    value: str = field(repr=False)
    """The value of the cookie. The `repr()` of the cookie leaves it out."""

    domain: str
    """
    The domain the cookie belongs to, or the host of the requested URL if the platform
    does not report it.
    """

    path: str = "/"
    """The path the cookie belongs to, or `/` if the platform does not report it."""

    expires: Optional[datetime] = None
    """
    When the cookie expires, in UTC and at most 9999-12-31, or `None` for a session
    cookie or if the platform does not report it.
    """

    is_secure: Optional[bool] = None
    """
    Whether the cookie is sent only over HTTPS, or `None` if the platform does not
    report it.
    """

    is_http_only: Optional[bool] = None
    """
    Whether the cookie is hidden from JavaScript, or `None` if the platform does not
    report it.
    """


@dataclass
class WebViewScrollEvent(ft.Event["WebView"]):
    """
    Event payload for `WebView.on_scroll`.

    Emitted when the page scroll position changes.
    """

    x: float
    """
    The value of the horizontal offset with the origin being at the
    leftmost of the `WebView`.
    """

    y: float
    """
    The value of the vertical offset with the origin being at the
    topmost of the `WebView`.
    """


@dataclass
class WebViewConsoleMessageEvent(ft.Event["WebView"]):
    """
    Event payload for `WebView.on_console_message`.
    """

    message: str
    """The message written to the console."""

    severity_level: LogLevelSeverity
    """The severity of a JavaScript log message."""


@dataclass
class WebViewJavaScriptEvent(ft.Event["WebView"]):
    """
    Event payload for `WebView.on_javascript_alert_dialog`.

    Represents a JavaScript `alert()` dialog request initiated by the loaded page.
    """

    message: str
    """The message to be displayed in the window."""

    url: str
    """The URL of the page requesting the dialog."""
