from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from flet.controls.base_control import control
from flet.controls.exceptions import FletUnsupportedPlatformException
from flet.controls.services.service import Service
from flet.controls.services.web_auth_desktop import (
    OAUTH_CALLBACK_PATH,
    LoopbackCapture,
    authenticate_loopback,
    finish_response,
    open_loopback_url,
)
from flet.controls.services.web_auth_web import (
    WEB_AUTH_CALLBACK_PATH,
    matches_callback_url,
)
from flet.controls.types import PagePlatform

__all__ = [
    "OAUTH_CALLBACK_PATH",
    "WEB_AUTH_CALLBACK_PATH",
    "WebAuth",
    "WebAuthError",
    "WebAuthSession",
]

logger = logging.getLogger("flet")
"""The `flet` logger."""


class WebAuthError(RuntimeError):
    """
    WebAuth failure with a stable, machine-readable `code`.

    Codes include `cancelled`, `timeout`, `popup_blocked`,
    `no_browser`, `invalid_url`, `invalid_redirect_url`, and
    `concurrent_authenticate`. The human-readable detail is the
    exception message.
    """

    def __init__(self, code: str, message: str | None = None) -> None:
        """Create the error from its `code`, with `message` as its detail (the
        code itself when not given)."""
        self.code = code
        super().__init__(message or code)


async def _open_loopback_url(url: str) -> None:
    """Open the desktop loopback authorize URL via the client (UrlLauncher)."""
    await open_loopback_url(url)


_background_tasks: set[asyncio.Task] = set()
"""Strong references to fire-and-forget tasks until they end."""

_CLIENT_REPLY_TIMEOUT_SECONDS = 5.0
"""How long a cancel, or bringing the window to the front, waits for the client."""

_DESKTOP_PLATFORMS = {
    PagePlatform.WINDOWS,
    PagePlatform.LINUX,
    PagePlatform.MACOS,
    "windows",
    "linux",
    "macos",
}
"""The platforms that sign in through a loopback listener when Python runs on the
same machine as the client."""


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

    _web_auth: WebAuth = field(repr=False)
    _callback_scheme: str | None = field(default=None, repr=False)
    _loopback: LoopbackCapture | None = field(default=None, repr=False)
    _done: bool = field(default=False, repr=False)
    _cancelled: bool = field(default=False, repr=False)
    _waiting: bool = field(default=False, repr=False)
    """Whether this session's :meth:`flet.WebAuthSession.authenticate` is waiting on
    the client. The
    client's cancel isn't per session, so only that session may send it."""

    _loopback_opener: Callable[[str], Any] | None = field(default=None, repr=False)
    """Opens the browser on desktop instead of :class:`flet.UrlLauncher`; receives the
    authorization URL and may return an awaitable. Set by :meth:`flet.Page.login` to
    honor its `on_open_authorization_url`."""

    async def authenticate(
        self,
        url: str,
        *,
        ephemeral: bool = False,
        timeout: float = 300,
        expect: Mapping[str, str] | None = None,
    ) -> str:
        """
        Open `url` in the system sign-in UI and return the full callback URL.

        Args:
            url: Authorization URL (built in Python with `redirect_url`,
                state, and PKCE).
            ephemeral: Prefer an ephemeral browser session when supported
                (iOS `ASWebAuthenticationSession`;
                Android Auth Tab ephemeral browsing). Ignored on web/desktop.
            timeout: Seconds to wait for the redirect before failing.
            expect: Optional query/fragment parameters the callback must
                carry to be accepted (see
                :func:`flet.controls.services.web_auth_web.matches_callback_url`).
                A non-matching callback is ignored and the wait continues
                on web, on desktop, and on Android's redirect activity. The
                iOS sheet and Android's Auth Tab end at the redirect they
                reach, so there it raises `invalid_callback`.
                `page.login` always passes its OAuth `state`.

        Returns:
            The full callback URL including query string
                (e.g. `com.example.app.auth://oauth_callback?code=...&state=...`,
                `https://app.example/web_auth_callback.html?code=...`, or
                `http://127.0.0.1:<port>/oauth_callback?code=...`).

        Raises:
            WebAuthError: If the session was already used, was cancelled
                before use, or authentication failed / timed out. Its
                `code` is stable for branching; the message is detail.
            asyncio.CancelledError: If the awaiting task is cancelled
                (the platform session is torn down first).
        """
        if self._cancelled:
            raise WebAuthError("cancelled", "WebAuth session was cancelled.")
        if self._done:
            raise WebAuthError(
                "already_used",
                "WebAuthSession.authenticate() can only be called once.",
            )
        self._done = True
        self._waiting = True
        try:
            if self._loopback is not None:
                raw = await self._web_auth._authenticate_loopback(
                    url=url,
                    loopback=self._loopback,
                    timeout=timeout,
                    expect=expect,
                    open_browser=self._loopback_opener,
                )
            else:
                raw = await self._web_auth._authenticate(
                    url=url,
                    redirect_url=self.redirect_url,
                    callback_scheme=self._callback_scheme,
                    ephemeral=ephemeral,
                    timeout=timeout,
                    expect=expect,
                )
        except (asyncio.TimeoutError, TimeoutError):
            await self._cancel_quietly()
            raise WebAuthError(
                "timeout", f"WebAuth timed out waiting for callback ({timeout}s)."
            ) from None
        except asyncio.CancelledError:
            await self._cancel_quietly()
            raise
        finally:
            self._waiting = False
        if isinstance(raw, dict):
            error = raw.get("error")
            if error:
                desc = raw.get("error_description") or error
                raise WebAuthError(str(error), str(desc))
            callback_url = raw.get("callback_url")
            if callback_url:
                callback_url = str(callback_url)
                if not matches_callback_url(callback_url, self.redirect_url, expect):
                    raise WebAuthError(
                        "invalid_callback",
                        "WebAuth callback did not match the session redirect "
                        "URL or expected parameters.",
                    )
                return callback_url
        if isinstance(raw, str) and raw:
            if not matches_callback_url(raw, self.redirect_url, expect):
                raise WebAuthError(
                    "invalid_callback",
                    "WebAuth callback did not match the session redirect URL "
                    "or expected parameters.",
                )
            return raw
        raise WebAuthError(
            "authenticate_failed", "WebAuth authenticate returned no callback URL."
        )

    async def _cancel_quietly(self) -> None:
        """Cancel this session, ignoring any error: for cleanup paths."""
        with contextlib.suppress(Exception):
            await self.cancel()

    async def finish(self, *, html: str | None = None, url: str | None = None) -> None:
        """
        Show how the sign-in went in the browser it came back from.

        On desktop, the user's own browser tab returns to the loopback
        listener, and stays open once the app has the callback: the app
        can't close it. That request is held until `finish()` answers it,
        so the tab can show the real outcome, decided after the token
        exchange. Without a call, the browser gets a neutral "You can close
        this window and return to the app." page after 30 seconds, or at
        once when the session is cancelled.

        Call it after `authenticate()` returns. Only the first call counts.
        On web and mobile it does nothing: the popup or sign-in sheet closes
        itself and the app shows the result.

        Args:
            html: The page to show.
            url: Where to send the browser instead, an absolute `http(s)`
                URL, such as the app's own "you're signed in" page.

        Raises:
            ValueError: If both are given, or `url` isn't an absolute
                `http(s)` URL.
        """
        finish_response(html=html, url=url)  # validates on every platform
        if self._loopback is not None:
            self._loopback.finish(html=html, url=url)

    async def cancel(self) -> None:
        """Cancel this session's in-flight authenticate (best-effort).

        Also releases a desktop loopback port when `authenticate()` was
        never called, and makes a later `authenticate()` fail with
        code `cancelled`. On web and mobile the sign-in is cancelled only
        while this session's `authenticate()` is waiting: cancelling a
        session that was never used, or has finished, leaves another
        session's sign-in alone.
        """
        self._cancelled = True
        if self._loopback is not None:
            await self._loopback.cancel()
            return
        # On web and mobile the client's cancel ends whatever sign-in it is
        # running. Only a session that is waiting owns that sign-in: one that
        # was never used, or has finished, must not end another's.
        if self._waiting:
            await self._web_auth._cancel()


@control("WebAuth")
class WebAuth(Service):
    """
    Protocol-agnostic service: open a sign-in page and capture the redirect URL.

    Knows nothing about OAuth. Used by :meth:`flet.Page.login` on Android/iOS,
    web, Windows, Linux, and macOS.
    """

    def _is_desktop_loopback_platform(self) -> bool:
        """Whether this page signs in through a loopback listener.

        Loopback binds and opens a browser on the machine running Python, so it
        is only correct on a desktop platform whose client is local to Python: a
        desktop client connected to remote Python doesn't use it.
        """
        if self.page.web or self.page.platform not in _DESKTOP_PLATFORMS:
            return False
        connection = getattr(self.page.session, "connection", None)
        return bool(getattr(connection, "local_data_transport", False))

    def _ensure_supported(self) -> None:
        """Check that this page can sign in with WebAuth.

        Raises:
            FletUnsupportedPlatformException: If the page runs on desktop with
                Python on another machine, or on a platform WebAuth doesn't
                support.
        """
        if self.page.web:
            return
        if self.page.platform in {
            PagePlatform.ANDROID,
            PagePlatform.IOS,
            "android",
            "ios",
        }:
            return
        if not self.page.web and self.page.platform in _DESKTOP_PLATFORMS:
            if self._is_desktop_loopback_platform():
                return
            raise FletUnsupportedPlatformException(
                "WebAuth loopback on desktop requires Python to run on the "
                "same machine as the client."
            )
        raise FletUnsupportedPlatformException(
            "WebAuth is supported on Android, iOS, web, Windows, Linux, and macOS."
        )

    async def _resolve_web_redirect_url(self, web_redirect_url: str | None) -> str:
        """Ask the browser (Dart) for the web redirect URL.

        Dart derives it from the real origin + base path, or validates an
        explicit same-origin override and fails immediately otherwise.
        """
        raw = await self._invoke_method(
            "resolve_web_redirect_url",
            {"web_redirect_url": web_redirect_url},
        )
        if isinstance(raw, dict):
            error = raw.get("error")
            if error:
                raise WebAuthError(
                    str(error), str(raw.get("error_description") or error)
                )
            redirect_url = raw.get("redirect_url")
            if redirect_url:
                return str(redirect_url)
        if isinstance(raw, str) and raw:
            return raw
        raise WebAuthError(
            "authenticate_failed",
            "WebAuth client did not return a web redirect URL.",
        )

    async def _resolve_mobile_callback_scheme(self) -> str | None:
        """Ask the client for the callback scheme registered at build time.

        `flet build` writes the scheme into the app (Android manifest
        meta-data / iOS `FletWebAuthCallbackScheme` Info.plist key) and the
        native plugin answers `get_callback_scheme`. Returns `None` when
        the build registered no scheme, or when the client cannot answer
        (e.g. a client built before this contract existed) — the caller then
        falls back to an explicit `callback_scheme` or fails.
        """
        try:
            raw = await self._invoke_method("resolve_mobile_callback_scheme", {})
        except Exception:
            return None
        if isinstance(raw, dict):
            scheme = raw.get("callback_scheme")
            if scheme:
                return str(scheme).strip().lower()
        elif isinstance(raw, str) and raw:
            return raw.strip().lower()
        return None

    async def start(
        self,
        *,
        callback_scheme: str | None = None,
        loopback_port: int | None = None,
        web_redirect_url: str | None = None,
    ) -> WebAuthSession:
        """
        Begin a WebAuth session and return the platform redirect URL.

        Args:
            callback_scheme: Custom URI scheme for mobile redirects
                (e.g. `com.example.myapp.auth`). On Android/iOS this is
                optional when the build registered a scheme (`flet build`
                does when the app opts in with `callback_scheme` under
                `[tool.flet.web_auth]` in `pyproject.toml`); pass it only for
                apps that registered none. When passed and the build did
                register a scheme, the two must match. Ignored on web and
                desktop.
            loopback_port: TCP port for desktop loopback redirects
                (`http://127.0.0.1:<port>/oauth_callback`). `None`
                (default) picks a free ephemeral port; an `int` pins
                that port (e.g. for Auth0). Ignored on mobile/web.
            web_redirect_url: Web-only explicit redirect URL override.
                Must be on the app's own origin (checked in the browser,
                failing immediately at `start()`); any path is allowed
                as long as the page there posts to the BroadcastChannel.
                When omitted, the browser derives
                `<origin><base>/web_auth_callback.html`. Ignored off web.

        Returns:
            A :class:`WebAuthSession` with `redirect_url` set.

        Raises:
            ValueError: On mobile, if no scheme was registered at build time
                and `callback_scheme` is missing, or if it differs from the
                registered one; on desktop, if `loopback_port` is out of
                range.
            WebAuthError: If the browser rejects a cross-origin
                `web_redirect_url` or returns no redirect URL.
            FletUnsupportedPlatformException: On unsupported platforms,
                in an embedded app on web, Android or iOS, or on
                remote-Python desktop.
        """
        self._ensure_supported()

        if (
            getattr(self.page, "embedded", False)
            and not self._is_desktop_loopback_platform()
        ):
            # On the web the host owns the page, the popup and the callback
            # channel; on Android/iOS, the callback scheme and the one
            # pending native session. Desktop loopback binds this app's own
            # port, so it stays available.
            raise FletUnsupportedPlatformException(
                "WebAuth is not supported in an embedded Flet app on the web, "
                "Android or iOS: the host owns the sign-in callback, so the "
                "host must handle authentication."
            )

        if self.page.web:
            redirect_url = await self._resolve_web_redirect_url(web_redirect_url)
            return WebAuthSession(
                redirect_url=redirect_url,
                _web_auth=self,
                _callback_scheme=None,
            )

        if self._is_desktop_loopback_platform():
            if loopback_port is not None and not 1 <= int(loopback_port) <= 65535:
                raise ValueError("loopback_port must be a TCP port number (1-65535).")
            loopback = await LoopbackCapture.bind(port=loopback_port)
            return WebAuthSession(
                redirect_url=loopback.redirect_url,
                _web_auth=self,
                _callback_scheme=None,
                _loopback=loopback,
            )

        scheme = (callback_scheme or "").strip().lower().rstrip(":/")
        build_scheme = await self._resolve_mobile_callback_scheme()
        if scheme and build_scheme and scheme != build_scheme:
            raise ValueError(
                f"callback_scheme {scheme!r} does not match the scheme "
                f"registered for this app at build time ({build_scheme!r}). "
                "Pass the registered scheme, or omit callback_scheme to "
                "use it."
            )
        scheme = scheme or build_scheme or ""
        if not scheme:
            raise ValueError(
                "WebAuth on Android and iOS needs a callback scheme, and this "
                "app was built without one. Add `callback_scheme = true` under "
                "`[tool.flet.web_auth]` in pyproject.toml (or build with "
                "`--web-auth-callback-scheme`), rebuild the app, and register "
                "`<bundle id>.auth://oauth_callback` with the identity "
                "provider. An app not built with `flet build` passes "
                "callback_scheme here instead."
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
        callback_scheme: str | None,
        ephemeral: bool,
        timeout: float,
        expect: Mapping[str, str] | None = None,
    ) -> dict:
        """Ask the client to run the sign-in and wait for its result: a dict with
        `callback_url`, or `error` and `error_description`."""
        self._ensure_supported()
        raw = await self._invoke_method(
            "authenticate",
            {
                "url": url,
                "redirect_url": redirect_url,
                "callback_scheme": callback_scheme,
                "ephemeral": ephemeral,
                "timeout": timeout,
                "expect": dict(expect) if expect else None,
            },
            timeout=timeout,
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
        expect: Mapping[str, str] | None = None,
        open_browser=None,
    ) -> dict:
        """Run a desktop sign-in on `loopback`, bringing the app window to the
        front once the browser comes back. Returns the same dict as
        `_authenticate()`."""
        self._ensure_supported()
        result = await authenticate_loopback(
            url=url,
            loopback=loopback,
            timeout=timeout,
            open_browser=open_browser or _open_loopback_url,
            expect=expect,
        )
        if result.get("callback_url"):
            # The sign-in ended in the user's browser: bring the app back in
            # front of it, without holding up the result.
            task = asyncio.create_task(self._window_to_front())
            _background_tasks.add(task)
            task.add_done_callback(_background_tasks.discard)
        return result

    async def _window_to_front(self) -> None:
        """Bring the app window in front of the browser, ignoring any error or a
        client that doesn't answer: the user may have switched already."""
        with contextlib.suppress(Exception):
            await asyncio.wait_for(
                self.page.window.to_front(), _CLIENT_REPLY_TIMEOUT_SECONDS
            )

    async def _open_popup(self, url: str) -> dict:
        """
        Open `url` in the web sign-in popup, and nothing more: for
        `page.login()`'s server-callback path, where the server, not WebAuth,
        receives the redirect. When the browser blocks the popup, the user
        is asked to continue, as `authenticate()` does.

        Returns `{"opened": True}`, or an error (`popup_blocked`,
        `cancelled`, `invalid_url`).
        """
        raw = await self._invoke_method(
            "open_popup",
            {"url": url},
            # The prompt waits for the user.
            timeout=3600,
        )
        return raw if isinstance(raw, dict) else {"opened": bool(raw)}

    async def _cancel(self) -> None:
        """Ask the client to cancel the pending sign-in.

        Waits for the client's answer for a bounded time and ignores any error: a
        client that is gone can't answer, and the timeout or cancellation that
        sent this must still reach its caller.
        """
        with contextlib.suppress(Exception):
            await asyncio.wait_for(
                self._invoke_method("cancel", {}), _CLIENT_REPLY_TIMEOUT_SECONDS
            )
