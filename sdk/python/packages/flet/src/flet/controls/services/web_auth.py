from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from flet.controls.base_control import control
from flet.controls.exceptions import FletUnsupportedPlatformException
from flet.controls.services.service import Service
from flet.controls.services.web_auth_desktop import (
    DEFAULT_LOOPBACK_PORT,
    LoopbackCapture,
    OAUTH_CALLBACK_PATH,
    authenticate_loopback,
)
from flet.controls.services.web_auth_web import (
    WEB_AUTH_CALLBACK_PATH,
    derive_web_redirect_url,
)
from flet.controls.types import PagePlatform
from flet.utils.browser import open_in_browser

__all__ = [
    "WebAuth",
    "WebAuthSession",
    "OAUTH_CALLBACK_PATH",
    "WEB_AUTH_CALLBACK_PATH",
]

_DESKTOP_PLATFORMS = {
    PagePlatform.WINDOWS,
    PagePlatform.LINUX,
    PagePlatform.MACOS,
    "windows",
    "linux",
    "macos",
}

@dataclass
class WebAuthSession:
    """
    A single WebAuth browser session.

    Created by :meth:`WebAuth.start`. Holds the platform redirect URL and
    completes authentication by opening the sign-in page and capturing the
    callback URL.
    """

    redirect_url: str
    """Platform-specific OAuth redirect / callback URL for this session."""

    _web_auth: "WebAuth" = field(repr=False)
    _callback_scheme: Optional[str] = field(default=None, repr=False)
    _loopback: Optional[LoopbackCapture] = field(default=None, repr=False)
    _done: bool = field(default=False, repr=False)

    async def authenticate(
        self,
        url: str,
        *,
        ephemeral: bool = False,
        timeout: float = 300,
    ) -> str:
        """
        Open ``url`` in the system sign-in UI and return the full callback URL.

        Args:
            url: Authorization URL (built in Python with ``redirect_url``,
                state, and PKCE).
            ephemeral: Prefer an ephemeral browser session when supported
                (iOS ``ASWebAuthenticationSession``;
                Android Auth Tab ephemeral browsing). Ignored on web/desktop.
            timeout: Seconds to wait for the redirect before failing.

        Returns:
            The full callback URL including query string
            (e.g. ``com.example.app.auth://oauth_callback?code=...&state=...``,
            ``https://app.example/web_auth_callback.html?code=...``, or
            ``http://127.0.0.1:8550/oauth_callback?code=...``).

        Raises:
            RuntimeError: If the session was already used or authentication
                failed / was cancelled.
        """
        if self._done:
            raise RuntimeError("WebAuthSession.authenticate() can only be called once.")
        self._done = True
        if self._loopback is not None:
            raw = await self._web_auth._authenticate_loopback(
                url=url,
                loopback=self._loopback,
                timeout=timeout,
            )
        else:
            raw = await self._web_auth._authenticate(
                url=url,
                redirect_url=self.redirect_url,
                callback_scheme=self._callback_scheme,
                ephemeral=ephemeral,
                timeout=timeout,
            )
        if isinstance(raw, dict):
            error = raw.get("error")
            if error:
                desc = raw.get("error_description") or error
                raise RuntimeError(str(desc))
            callback_url = raw.get("callback_url")
            if callback_url:
                return str(callback_url)
        if isinstance(raw, str) and raw:
            return raw
        raise RuntimeError("WebAuth authenticate returned no callback URL.")

    async def cancel(self) -> None:
        """Cancel an in-flight authenticate (best-effort)."""
        if self._loopback is not None:
            await self._loopback.cancel()
            return
        await self._web_auth._cancel()


@control("WebAuth")
class WebAuth(Service):
    """
    Protocol-agnostic service: open a sign-in page and capture the redirect URL.

    Knows nothing about OAuth. Used by :meth:`flet.Page.login` on Android/iOS,
    web, Windows, Linux, and macOS.
    """

    def _is_desktop_loopback_platform(self) -> bool:
        return not self.page.web and self.page.platform in _DESKTOP_PLATFORMS

    def _ensure_supported(self) -> None:
        if self.page.web:
            return
        if self.page.platform in {
            PagePlatform.ANDROID,
            PagePlatform.IOS,
            "android",
            "ios",
        }:
            return
        if self._is_desktop_loopback_platform():
            return
        raise FletUnsupportedPlatformException(
            "WebAuth is supported on Android, iOS, web, Windows, Linux, and macOS."
        )

    @staticmethod
    def _web_redirect_url(page_url: Optional[str], page_base_path: str = "/") -> str:
        return derive_web_redirect_url(page_url, page_base_path)

    async def start(
        self,
        *,
        callback_scheme: Optional[str] = None,
        loopback_port: Optional[int] = None,
    ) -> WebAuthSession:
        """
        Begin a WebAuth session and return the platform redirect URL.

        Args:
            callback_scheme: Custom URI scheme for mobile redirects
                (e.g. ``com.example.myapp.auth``). Required on Android/iOS.
                Must match the scheme registered at build time (default
                ``<bundle id>.auth``). Ignored on web and desktop.
            loopback_port: TCP port for desktop loopback redirects
                (``http://127.0.0.1:<port>/oauth_callback``). Defaults to
                ``8550`` when omitted. Ignored on mobile/web.

        Returns:
            A :class:`WebAuthSession` with ``redirect_url`` set.

        Raises:
            ValueError: If ``callback_scheme`` is missing on mobile, or the
                page URL is missing/invalid on web.
            FletUnsupportedPlatformException: On unsupported platforms.
        """
        self._ensure_supported()

        if self.page.web:
            page = self.page
            redirect_url = self._web_redirect_url(
                page.url,
                getattr(page.session.connection, "page_base_path", "/") or "/",
            )
            return WebAuthSession(
                redirect_url=redirect_url,
                _web_auth=self,
                _callback_scheme=None,
            )

        if self._is_desktop_loopback_platform():
            port = (
                DEFAULT_LOOPBACK_PORT
                if loopback_port is None
                else int(loopback_port)
            )
            if port <= 0:
                raise ValueError("loopback_port must be a positive integer.")
            loopback = await LoopbackCapture.bind(port=port)
            return WebAuthSession(
                redirect_url=loopback.redirect_url,
                _web_auth=self,
                _callback_scheme=None,
                _loopback=loopback,
            )

        scheme = (callback_scheme or "").strip().lower().rstrip(":/")
        if not scheme:
            raise ValueError(
                "callback_scheme is required on Android/iOS for WebAuth. "
                "Pass the scheme registered for this app "
                "(default: <bundle id>.auth)."
            )
        # Custom-scheme host mirrors the desktop loopback /oauth_callback path.
        redirect_url = f"{scheme}://{OAUTH_CALLBACK_PATH.lstrip('/')}"
        return WebAuthSession(
            redirect_url=redirect_url,
            _web_auth=self,
            _callback_scheme=scheme,
        )

    async def _authenticate(
        self,
        *,
        url: str,
        redirect_url: str,
        callback_scheme: Optional[str],
        ephemeral: bool,
        timeout: float,
    ) -> dict:
        self._ensure_supported()
        raw = await self._invoke_method(
            "authenticate",
            {
                "url": url,
                "redirect_url": redirect_url,
                "callback_scheme": callback_scheme,
                "ephemeral": ephemeral,
                "timeout": timeout,
            },
        )
        if isinstance(raw, dict):
            return raw
        return {"callback_url": raw}

    async def _authenticate_loopback(
        self,
        *,
        url: str,
        loopback: LoopbackCapture,
        timeout: float,
    ) -> dict:
        self._ensure_supported()
        return await authenticate_loopback(
            url=url,
            loopback=loopback,
            timeout=timeout,
            open_browser=open_in_browser,
        )

    async def _cancel(self) -> None:
        try:
            await self._invoke_method("cancel", {})
        except Exception:
            pass
