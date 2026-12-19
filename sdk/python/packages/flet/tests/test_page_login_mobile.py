"""Mobile page.login uses WebAuth; skips web oauth_authorize."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import Any
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlparse

import pytest

from flet.auth.authorization import Authorization
from flet.auth.authorization_service import AuthorizationService
from flet.auth.oauth_provider import OAuthProvider
from flet.auth.providers.auth0_oauth_provider import Auth0OAuthProvider
from flet.auth.providers.azure_oauth_provider import AzureOAuthProvider
from flet.auth.providers.github_oauth_provider import GitHubOAuthProvider
from flet.auth.providers.google_oauth_provider import GoogleOAuthProvider
from flet.controls.core.window import Window
from flet.controls.page import LoginEvent
from flet.controls.services.web_auth import WebAuth, WebAuthError
from flet.controls.types import PagePlatform
from flet.messaging.connection import Connection
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub


async def _flush(times: int = 20) -> None:
    """Let page-owned background login tasks run to completion."""
    for _ in range(times):
        await asyncio.sleep(0)


class _Conn(Connection):
    def __init__(self):
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.page_name = "/"
        self.oauth_authorize_calls: list[dict[str, Any]] = []

    def send_message(self, message):
        pass

    def oauth_authorize(self, attrs: dict[str, Any]):
        self.oauth_authorize_calls.append(attrs)


def _make_provider(**kwargs) -> OAuthProvider:
    redirect_url = kwargs.pop("redirect_url", "myapp://oauth-callback")
    return OAuthProvider(
        client_id="cid",
        client_secret="csecret",
        authorization_endpoint="https://example.com/authorize",
        token_endpoint="https://example.com/token",
        redirect_url=redirect_url,
        code_verifier="provider-verifier",
        code_challenge="provider-challenge",
        code_challenge_method="S256",
        **kwargs,
    )


class _FakeWebAuthSession:
    def __init__(
        self,
        redirect_url: str,
        *,
        callback_url: str | None = None,
        raise_error: str | None = None,
    ):
        self.redirect_url = redirect_url
        self._callback_url = callback_url
        self._raise_error = raise_error
        self.authenticate_calls: list[dict[str, Any]] = []
        self.cancel_calls = 0
        self.finish_calls: list[dict[str, Any]] = []

    async def authenticate(
        self,
        url: str,
        *,
        ephemeral: bool = False,
        timeout: float = 300,
        expect: dict[str, str] | None = None,
    ):
        self.authenticate_calls.append(
            {"url": url, "ephemeral": ephemeral, "expect": expect}
        )
        if self._raise_error:
            raise RuntimeError(self._raise_error)
        assert self._callback_url is not None
        return self._callback_url

    async def cancel(self):
        self.cancel_calls += 1

    async def finish(self, *, html=None, url=None):
        self.finish_calls.append({"html": html, "url": url})


class _FakeWebAuth:
    last: _FakeWebAuth | None = None

    def __init__(self):
        _FakeWebAuth.last = self
        self.start_calls: list[str | None] = []
        self.loopback_port_calls: list[int | None] = []
        self._callback_url: str | None = None
        self._raise_on_auth: str | None = None
        self.session: _FakeWebAuthSession | None = None

    async def start(
        self,
        *,
        callback_scheme: str | None = None,
        loopback_port: int | None = None,
        web_redirect_url: str | None = None,
    ):
        self.start_calls.append(callback_scheme)
        self.loopback_port_calls.append(loopback_port)
        self.web_redirect_url_calls = getattr(self, "web_redirect_url_calls", [])
        self.web_redirect_url_calls.append(web_redirect_url)
        if not callback_scheme:
            raise ValueError("callback_scheme is required on Android/iOS for WebAuth.")
        self.session = _FakeWebAuthSession(
            f"{callback_scheme}://oauth_callback",
            callback_url=self._callback_url,
            raise_error=self._raise_on_auth,
        )
        return self.session


def _install_fake_webauth(
    monkeypatch,
    *,
    callback_url: str | None = None,
    raise_on_auth: str | None = None,
) -> type[_FakeWebAuth]:
    def factory():
        fake = _FakeWebAuth()
        fake._callback_url = callback_url
        fake._raise_on_auth = raise_on_auth
        return fake

    monkeypatch.setattr("flet.controls.page.WebAuth", factory)
    return _FakeWebAuth


@pytest.mark.asyncio
async def test_login_android_missing_callback_scheme_raises(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID
    _install_fake_webauth(monkeypatch)

    with pytest.raises(ValueError, match="callback_scheme"):
        await page.login(_make_provider())

    assert conn.oauth_authorize_calls == []


@pytest.mark.asyncio
async def test_login_android_webauth_success_skips_oauth_authorize(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    # callback built after we know state — use a side-effecting fake
    captured: dict[str, Any] = {}

    class _DynamicFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            session = await super().start(
                callback_scheme=callback_scheme, loopback_port=loopback_port
            )

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                session.authenticate_calls.append({"url": url, "ephemeral": ephemeral})
                qs = parse_qs(urlparse(url).query)
                state = qs.get("state", [""])[0]
                captured["auth_url"] = url
                return f"{session.redirect_url}?code=auth-code&state={state}"

            session.authenticate = authenticate  # type: ignore[method-assign]
            return session

    monkeypatch.setattr("flet.controls.page.WebAuth", _DynamicFake)

    async def fake_request_token(self, code: str, *, code_verifier=None):
        assert code == "auth-code"
        # Shared provider PKCE fields must not be mutated.
        assert self.provider.code_verifier == "provider-verifier"
        assert self.provider.code_challenge == "provider-challenge"
        # ensure_pkce stored a per-request verifier on the auth service.
        assert self._AuthorizationService__request_code_verifier
        captured["request_verifier"] = self._AuthorizationService__request_code_verifier

    monkeypatch.setattr(AuthorizationService, "request_token", fake_request_token)

    provider = _make_provider()
    auth = await page.login(
        provider,
        callback_scheme="com.example.app.auth",
        on_open_authorization_url=AsyncMock(),
        complete_page_html="<html/>",
        redirect_to_page=True,
    )
    await _flush()

    assert conn.oauth_authorize_calls == []
    assert "redirect_uri=com.example.app.auth" in captured["auth_url"]
    assert "code_challenge=" in captured["auth_url"]
    assert provider.code_verifier == "provider-verifier"
    assert provider.code_challenge == "provider-challenge"
    assert auth is page.auth

    await _flush()
    assert login_events
    assert not login_events[0].error


@pytest.mark.asyncio
async def test_login_android_invalid_state_skips_token(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    _install_fake_webauth(
        monkeypatch,
        callback_url="com.example.app.auth://oauth_callback?code=auth-code&state=wrong",
    )
    request_token = AsyncMock()
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    await _flush()

    request_token.assert_not_awaited()
    assert login_events
    assert login_events[0].error == "invalid_state"


@pytest.mark.asyncio
async def test_login_android_webauth_cancelled_emits_error(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    _install_fake_webauth(monkeypatch, raise_on_auth="cancelled")
    request_token = AsyncMock()
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    await _flush()

    assert conn.oauth_authorize_calls == []
    request_token.assert_not_awaited()
    assert login_events
    assert login_events[0].error == "authorize_failed"


@pytest.mark.asyncio
async def test_login_android_webauth_error_code_is_preserved(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    _install_fake_webauth(monkeypatch)

    async def _raise_cancelled(self, url, **kwargs):
        raise WebAuthError("cancelled", "Authorization cancelled by user.")

    monkeypatch.setattr(_FakeWebAuthSession, "authenticate", _raise_cancelled)
    request_token = AsyncMock()
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    await _flush()

    request_token.assert_not_awaited()
    assert login_events
    assert login_events[0].error == "cancelled"
    assert login_events[0].error_description == "Authorization cancelled by user."


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "platform",
    [PagePlatform.WINDOWS, PagePlatform.LINUX, PagePlatform.MACOS],
)
async def test_login_desktop_uses_webauth(monkeypatch, platform):
    conn = _Conn()
    conn.local_data_transport = True  # Python runs on the client machine
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = platform

    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    class _DesktopFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            self.start_calls.append(callback_scheme)
            self.loopback_port_calls.append(loopback_port)
            self.session = _FakeWebAuthSession(
                "http://127.0.0.1:8550/oauth_callback",
                callback_url=(
                    "http://127.0.0.1:8550/oauth_callback?code=desk&state=will-replace"
                ),
            )

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                parsed = urlparse(url)
                state = parse_qs(parsed.query).get("state", [None])[0]
                self.session.authenticate_calls.append(
                    {"url": url, "ephemeral": ephemeral}
                )
                return f"http://127.0.0.1:8550/oauth_callback?code=desk&state={state}"

            self.session.authenticate = authenticate  # type: ignore[method-assign]
            return self.session

    def factory():
        return _DesktopFake()

    monkeypatch.setattr("flet.controls.page.WebAuth", factory)
    request_token = AsyncMock()
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    await page.login(_make_provider())
    await _flush()

    fake = _FakeWebAuth.last
    assert fake is not None
    assert fake.start_calls == [None]
    assert fake.loopback_port_calls == [None]
    assert conn.oauth_authorize_calls == []
    request_token.assert_awaited_once()
    assert login_events
    assert not login_events[0].error
    # The browser tab that came back is told the sign-in worked.
    assert len(fake.session.finish_calls) == 1
    assert "You're signed in" in fake.session.finish_calls[0]["html"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "token_error, complete_page_html, shown",
    [
        (None, "<p>Welcome back</p>", "<p>Welcome back</p>"),
        (RuntimeError("bad code"), "<p>Welcome back</p>", "didn't finish"),
        (RuntimeError("bad code"), None, "didn't finish"),
    ],
)
async def test_desktop_browser_is_shown_how_the_sign_in_went(
    monkeypatch, token_error, complete_page_html, shown
):
    """complete_page_html is the success page; a failure says so instead."""
    page = _page()
    page.platform = PagePlatform.WINDOWS
    page.session.connection.local_data_transport = True

    class _DesktopFake(_FakeWebAuth):
        async def start(self, **kwargs):
            self.session = _FakeWebAuthSession("http://127.0.0.1:9/oauth_callback")

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                state = parse_qs(urlparse(url).query)["state"][0]
                return f"http://127.0.0.1:9/oauth_callback?code=c&state={state}"

            self.session.authenticate = authenticate  # type: ignore[method-assign]
            return self.session

    monkeypatch.setattr("flet.controls.page.WebAuth", _DesktopFake)
    monkeypatch.setattr(
        AuthorizationService,
        "request_token",
        AsyncMock(side_effect=token_error),
    )

    await page.login(_make_provider(), complete_page_html=complete_page_html)
    await _flush()

    finish_calls = _FakeWebAuth.last.session.finish_calls
    assert len(finish_calls) == 1
    assert shown in finish_calls[0]["html"]


@pytest.mark.asyncio
async def test_login_web_uses_webauth_by_default(monkeypatch):
    conn = _Conn()
    conn.page_url = "http://127.0.0.1:8550/"
    session = Session(conn)
    page = session.page
    page.web = True
    page.platform = PagePlatform.ANDROID

    class _WebFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            self.start_calls.append(callback_scheme)
            self.loopback_port_calls.append(loopback_port)
            self.session = _FakeWebAuthSession(
                "http://127.0.0.1:8550/web_auth_callback.html",
            )

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                self.session.authenticate_calls.append(
                    {"url": url, "ephemeral": ephemeral}
                )
                qs = parse_qs(urlparse(url).query)
                state = qs.get("state", [""])[0]
                return f"{self.session.redirect_url}?code=web-code&state={state}"

            self.session.authenticate = authenticate  # type: ignore[method-assign]
            return self.session

    monkeypatch.setattr("flet.controls.page.WebAuth", _WebFake)
    monkeypatch.setattr(
        AuthorizationService, "request_token", AsyncMock(return_value=None)
    )

    provider = _make_provider()
    provider.redirect_url = None  # no server callback → WebAuth on web
    await page.login(provider)
    await _flush()

    fake = _WebFake.last
    assert fake is not None
    assert fake.session is not None
    assert fake.session.redirect_url == "http://127.0.0.1:8550/web_auth_callback.html"
    assert conn.oauth_authorize_calls == []
    assert "redirect_uri=" in fake.session.authenticate_calls[-1]["url"]


@pytest.mark.asyncio
async def test_login_web_legacy_path_still_opens_window(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = True
    page.platform = PagePlatform.ANDROID

    opened: list[str] = []

    async def fake_open_window(self, url, **kwargs):
        opened.append(url)

    monkeypatch.setattr(
        "flet.controls.page.UrlLauncher.open_window",
        fake_open_window,
    )

    async def custom_open(url: str) -> None:
        opened.append(f"custom:{url}")

    await page.login(_make_provider(), on_open_authorization_url=custom_open)

    assert len(conn.oauth_authorize_calls) == 1
    assert any(u.startswith("custom:") for u in opened)


@pytest.mark.asyncio
async def test_logout_forces_ephemeral_reauth_on_next_login(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID

    class _DynamicFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            sess = await super().start(
                callback_scheme=callback_scheme, loopback_port=loopback_port
            )

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                sess.authenticate_calls.append({"url": url, "ephemeral": ephemeral})
                qs = parse_qs(urlparse(url).query)
                state = qs.get("state", [""])[0]
                return f"{sess.redirect_url}?code=auth-code&state={state}"

            sess.authenticate = authenticate  # type: ignore[method-assign]
            return sess

    monkeypatch.setattr("flet.controls.page.WebAuth", _DynamicFake)
    monkeypatch.setattr(
        AuthorizationService, "request_token", AsyncMock(return_value=None)
    )

    provider = _make_provider(authorization_params={"resource": "api"})

    await page.login(provider, callback_scheme="com.example.app.auth")
    await _flush()
    fake1 = _DynamicFake.last
    assert fake1 and fake1.session
    assert fake1.session.authenticate_calls[-1]["ephemeral"] is False
    assert "prompt=login" not in fake1.session.authenticate_calls[-1]["url"]

    page.logout()
    assert page.auth is None

    await page.login(provider, callback_scheme="com.example.app.auth")
    await _flush()
    fake2 = _DynamicFake.last
    assert fake2 and fake2.session
    call = fake2.session.authenticate_calls[-1]
    assert call["ephemeral"] is True
    assert "prompt=login" in call["url"]
    assert "max_age=0" in call["url"]
    assert "resource=api" in call["url"]
    assert provider.authorization_params == {"resource": "api"}

    await page.login(provider, callback_scheme="com.example.app.auth")
    await _flush()
    fake3 = _DynamicFake.last
    assert fake3 and fake3.session
    assert fake3.session.authenticate_calls[-1]["ephemeral"] is False
    assert "prompt=login" not in fake3.session.authenticate_calls[-1]["url"]


@pytest.mark.asyncio
async def test_web_logout_reauth_does_not_mutate_provider(monkeypatch):
    conn = _Conn()
    conn.page_url = "http://127.0.0.1:8550/"
    session = Session(conn)
    page = session.page
    page.web = True
    page.platform = PagePlatform.ANDROID

    class _WebFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            self.start_calls.append(callback_scheme)
            self.loopback_port_calls.append(loopback_port)
            self.session = _FakeWebAuthSession(
                "http://127.0.0.1:8550/web_auth_callback.html",
            )

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                self.session.authenticate_calls.append(
                    {"url": url, "ephemeral": ephemeral}
                )
                qs = parse_qs(urlparse(url).query)
                state = qs.get("state", [""])[0]
                return f"{self.session.redirect_url}?code=web-code&state={state}"

            self.session.authenticate = authenticate  # type: ignore[method-assign]
            return self.session

    monkeypatch.setattr("flet.controls.page.WebAuth", _WebFake)
    monkeypatch.setattr(
        AuthorizationService, "request_token", AsyncMock(return_value=None)
    )

    provider = _make_provider(authorization_params={"resource": "api"})
    provider.redirect_url = None  # no server callback → WebAuth on web
    page.logout()
    await page.login(provider)
    await _flush()

    assert provider.authorization_params == {"resource": "api"}
    fake = _WebFake.last
    assert fake and fake.session
    url = fake.session.authenticate_calls[-1]["url"]
    assert "prompt=login" in url
    assert "max_age=0" in url
    assert "resource=api" in url


# ---------------------------------------------------------------------------
# Plan 004: path selection, fire-and-forget, login binding, Authorization compat
# ---------------------------------------------------------------------------


def test_builtin_providers_redirect_url_optional():
    assert GitHubOAuthProvider("cid", "secret").redirect_url is None
    assert GoogleOAuthProvider("cid", "secret").redirect_url is None
    assert AzureOAuthProvider("cid", "secret").redirect_url is None
    assert Auth0OAuthProvider("example.auth0.com", "cid", "secret").redirect_url is None
    # Still accepted (not deprecated) when an app registers a server callback.
    assert (
        GitHubOAuthProvider(
            "cid", "secret", "https://app.example.com/oauth_callback"
        ).redirect_url
        == "https://app.example.com/oauth_callback"
    )


@pytest.mark.asyncio
async def test_login_web_redirect_url_set_uses_server_callback(monkeypatch):
    """Served web + provider.redirect_url → server callback, as on main."""
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = True

    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    sessions_started: list[bool] = []

    async def fake_start(self, **kwargs):
        sessions_started.append(True)

    monkeypatch.setattr("flet.controls.services.web_auth.WebAuth.start", fake_start)

    opened: list[str] = []

    async def fake_open_popup(self, url):
        opened.append(url)
        return {"opened": True}

    monkeypatch.setattr(
        "flet.controls.services.web_auth.WebAuth._open_popup", fake_open_popup
    )
    request_token = AsyncMock(return_value=None)
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    provider = _make_provider(redirect_url="https://app.example.com/oauth_callback")
    auth = await page.login(provider)
    await _flush()

    # Server callback: state stored server-side, and no WebAuth session; the
    # popup opens through WebAuth only for its blocked-popup prompt.
    assert sessions_started == []
    assert len(conn.oauth_authorize_calls) == 1
    assert opened and "redirect_uri=https%3A%2F%2Fapp.example.com" in opened[0]

    # Completion without complete_page_html fires on_login (issue 4).
    await page._authorize_callback({"state": auth.state, "code": "srv-code"})
    await _flush()
    request_token.assert_awaited_once()
    assert login_events and not login_events[0].error


@pytest.mark.asyncio
async def test_login_pyodide_redirect_url_warns_and_uses_webauth(monkeypatch, caplog):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = True
    page.pyodide = True

    class _WebFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            self.start_calls.append(callback_scheme)
            self.session = _FakeWebAuthSession(
                "http://127.0.0.1:8550/web_auth_callback.html",
            )

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                self.session.authenticate_calls.append(
                    {"url": url, "ephemeral": ephemeral}
                )
                state = parse_qs(urlparse(url).query).get("state", [""])[0]
                return f"{self.session.redirect_url}?code=c&state={state}"

            self.session.authenticate = authenticate  # type: ignore[method-assign]
            return self.session

    monkeypatch.setattr("flet.controls.page.WebAuth", _WebFake)
    monkeypatch.setattr(
        AuthorizationService, "request_token", AsyncMock(return_value=None)
    )

    with caplog.at_level(logging.WARNING):
        await page.login(_make_provider())  # redirect_url set, but Pyodide
        await _flush()

    assert conn.oauth_authorize_calls == []
    fake = _WebFake.last
    assert fake is not None and fake.session is not None
    assert fake.session.authenticate_calls  # WebAuth path taken
    assert any("redirect_url" in r.message for r in caplog.records)


@pytest.mark.asyncio
async def test_login_pyodide_server_callback_selector_raises(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = True
    page.pyodide = True
    _install_fake_webauth(monkeypatch)

    with pytest.raises(ValueError, match="[Pp]yodide"):
        await page.login(_make_provider(), complete_page_html="<html/>")
    assert conn.oauth_authorize_calls == []


def _blocking_webauth(monkeypatch, release: asyncio.Event):
    """Fake WebAuth whose authenticate() waits for `release`."""

    class _BlockingFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            self.start_calls.append(callback_scheme)
            self.session = _FakeWebAuthSession(f"{callback_scheme}://oauth_callback")

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                self.session.authenticate_calls.append(
                    {"url": url, "ephemeral": ephemeral, "expect": expect}
                )
                state = parse_qs(urlparse(url).query).get("state", [""])[0]
                await release.wait()
                return f"{self.session.redirect_url}?code=blk&state={state}"

            self.session.authenticate = authenticate  # type: ignore[method-assign]
            return self.session

    monkeypatch.setattr("flet.controls.page.WebAuth", _BlockingFake)
    return _BlockingFake


@pytest.mark.asyncio
async def test_login_is_fire_and_forget(monkeypatch):
    """Code after await page.login() runs before the user finishes (main)."""
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID

    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    release = asyncio.Event()
    fake_cls = _blocking_webauth(monkeypatch, release)
    monkeypatch.setattr(
        AuthorizationService, "request_token", AsyncMock(return_value=None)
    )

    auth = await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    await _flush(3)

    # login() returned while authenticate() is still waiting for the user.
    fake = fake_cls.last
    assert fake is not None and fake.session is not None
    assert fake.session.authenticate_calls  # authorize page was opened
    assert auth is page.auth
    assert login_events == []
    # page.login always binds the wait to its own state via expect.
    state = parse_qs(urlparse(fake.session.authenticate_calls[0]["url"]).query)[
        "state"
    ][0]
    assert fake.session.authenticate_calls[0]["expect"] == {"state": state}

    release.set()
    await _flush()
    assert login_events and not login_events[0].error


@pytest.mark.asyncio
async def test_logout_during_pending_login_discards_completion(monkeypatch):
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID

    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    release = asyncio.Event()
    _blocking_webauth(monkeypatch, release)
    request_token = AsyncMock(return_value=None)
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    await _flush(3)
    page.logout()
    release.set()
    await _flush()

    # Late completion publishes nothing: no token exchange, no on_login.
    request_token.assert_not_awaited()
    assert login_events == []
    assert page.auth is None


@pytest.mark.asyncio
async def test_supersede_during_token_exchange_publishes_nothing(monkeypatch):
    """Logout while the token exchange is in flight: no on_login afterwards.

    The exchange ignores cancellation (the HTTP request is already on the
    wire), so only the login-generation guard can stop publication. This
    test fails if that guard is removed.
    """
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID

    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    release = asyncio.Event()
    fake_cls = _blocking_webauth(monkeypatch, release)
    release.set()  # authenticate returns immediately

    entered = asyncio.Event()

    async def stubborn_request_token(self, code: str, *, code_verifier=None):
        entered.set()
        try:
            await asyncio.Event().wait()  # in-flight token request
        except asyncio.CancelledError:
            # The request completes anyway despite cancellation.
            return

    monkeypatch.setattr(AuthorizationService, "request_token", stubborn_request_token)

    await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    for _ in range(50):
        if entered.is_set():
            break
        await asyncio.sleep(0)
    assert entered.is_set(), "token exchange never started"

    page.logout()
    await _flush()

    assert login_events == []
    assert page.auth is None
    assert fake_cls.last is not None


@pytest.mark.asyncio
async def test_cancellation_resistant_authenticate_discarded_after_logout(
    monkeypatch,
):
    """A session that returns a callback despite cancel publishes nothing.

    Only the login-generation guard (checked before token exchange) can
    discard this completion; this test fails if that guard is removed.
    """
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID

    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    class _StubbornFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            self.session = _FakeWebAuthSession(f"{callback_scheme}://oauth_callback")

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                self.session.authenticate_calls.append(
                    {"url": url, "ephemeral": ephemeral, "expect": expect}
                )
                state = parse_qs(urlparse(url).query).get("state", [""])[0]
                # The native session completed anyway, ignoring our cancel.
                with contextlib.suppress(asyncio.CancelledError):
                    await asyncio.Event().wait()
                return f"{self.session.redirect_url}?code=late&state={state}"

            self.session.authenticate = authenticate  # type: ignore[method-assign]
            return self.session

    monkeypatch.setattr("flet.controls.page.WebAuth", _StubbornFake)
    request_token = AsyncMock(return_value=None)
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    await _flush(3)
    page.logout()
    await _flush()

    request_token.assert_not_awaited()
    assert login_events == []
    assert page.auth is None


@pytest.mark.asyncio
async def test_login_old_authorization_signature_still_works(monkeypatch, caplog):
    """Custom Authorization classes with the pre-1.2 signatures keep working."""
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.ANDROID

    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    token_codes: list[str] = []

    class OldAuth(Authorization):
        def __init__(self, provider, fetch_user=True, fetch_groups=False, scope=None):
            self.provider = provider

        def get_authorization_data(self):  # old signature: no kwargs
            return (
                "https://example.com/authorize?state=old-state",
                "old-state",
            )

        async def request_token(self, code):  # old signature: no code_verifier
            token_codes.append(code)

        async def dehydrate_token(self, saved_token):
            pass

        async def get_token(self):
            return None

    class _OldFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, loopback_port=None, **kwargs):
            self.session = _FakeWebAuthSession(
                f"{callback_scheme}://oauth_callback",
                callback_url=(
                    f"{callback_scheme}://oauth_callback?code=old-code&state=old-state"
                ),
            )
            return self.session

    monkeypatch.setattr("flet.controls.page.WebAuth", _OldFake)

    with caplog.at_level(logging.WARNING, logger="flet"):
        await page.login(
            _make_provider(),
            callback_scheme="com.example.app.auth",
            authorization=OldAuth,
        )
        await _flush()

    assert token_codes == ["old-code"]
    assert login_events and not login_events[0].error
    # Its URL can't carry WebAuth's redirect: a real provider wouldn't come
    # back, so it is told why rather than left to time out.
    assert "OldAuth.get_authorization_data() takes no redirect_url" in caplog.text


@pytest.mark.asyncio
async def test_login_desktop_remote_python_skips_loopback(monkeypatch):
    """local_data_transport falsy → no WebAuth loopback bind (plan 004 C)."""
    conn = _Conn()
    assert conn.local_data_transport is False
    session = Session(conn)
    page = session.page
    page.web = False
    page.platform = PagePlatform.WINDOWS

    webauth_created: list[bool] = []

    def factory():
        webauth_created.append(True)
        return _FakeWebAuth()

    monkeypatch.setattr("flet.controls.page.WebAuth", factory)

    launched: list[str] = []

    async def fake_launch_url(self, url, **kwargs):
        launched.append(url)
        return True

    monkeypatch.setattr("flet.controls.page.UrlLauncher.launch_url", fake_launch_url)

    await page.login(_make_provider())
    await _flush()

    assert webauth_created == []  # LoopbackCapture.bind never reached
    assert len(conn.oauth_authorize_calls) == 1
    assert launched  # authorization page opened from the client side


# --- review follow-ups (#7179) ------------------------------------------------


# The page holds its session weakly: keep each test's alive.
_sessions: list[Session] = []


def _page(*, web: bool = False):
    session = Session(_Conn())
    _sessions.append(session)
    page = session.page
    page.web = web
    if not web:
        page.platform = PagePlatform.ANDROID
    return page


def _android_page():
    return _page()


@pytest.mark.asyncio
async def test_callback_params_come_from_query_and_fragment(monkeypatch):
    """A redirect URL with its own query, and the response in the fragment."""
    page = _android_page()
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    class _FragmentFake(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, **kwargs):
            session = await super().start(callback_scheme=callback_scheme)

            async def authenticate(url, *, ephemeral=False, timeout=300, expect=None):
                state = parse_qs(urlparse(url).query)["state"][0]
                return f"{session.redirect_url}?tenant=t#code=frag-code&state={state}"

            session.authenticate = authenticate  # type: ignore[method-assign]
            return session

    monkeypatch.setattr("flet.controls.page.WebAuth", _FragmentFake)
    request_token = AsyncMock(return_value=None)
    monkeypatch.setattr(AuthorizationService, "request_token", request_token)

    await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    await _flush()

    assert login_events and not login_events[0].error
    assert request_token.await_args.args[0] == "frag-code"


@pytest.mark.asyncio
async def test_a_webauth_error_from_start_raises_with_its_code(monkeypatch):
    page = _android_page()

    class _Refusing(_FakeWebAuth):
        async def start(self, **kwargs):
            raise WebAuthError("invalid_redirect_url", "Not this origin.")

    monkeypatch.setattr("flet.controls.page.WebAuth", _Refusing)

    with pytest.raises(WebAuthError) as exc:
        await page.login(_make_provider(), callback_scheme="com.example.app.auth")
    assert exc.value.code == "invalid_redirect_url"


@pytest.mark.asyncio
async def test_a_start_that_resumes_after_logout_is_dropped(monkeypatch):
    page = _android_page()
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login
    resume = asyncio.Event()

    class _Slow(_FakeWebAuth):
        async def start(self, *, callback_scheme=None, **kwargs):
            await resume.wait()
            return await super().start(callback_scheme=callback_scheme)

    monkeypatch.setattr("flet.controls.page.WebAuth", _Slow)
    _Slow._callback_url = "com.example.app.auth://oauth_callback?code=c&state=x"

    login = asyncio.create_task(
        page.login(_make_provider(), callback_scheme="com.example.app.auth")
    )
    await _flush()
    page.logout()
    resume.set()
    await login
    await _flush()

    session = _FakeWebAuth.last.session
    assert session is not None
    assert session.authenticate_calls == []  # sign-in never opened
    assert session.cancel_calls == 1  # its session released
    assert login_events == []


@pytest.mark.asyncio
async def test_a_failing_authorization_url_releases_the_session(monkeypatch):
    page = _android_page()
    _install_fake_webauth(monkeypatch)

    class _Broken(AuthorizationService):
        def get_authorization_data(self, *args, **kwargs):
            raise RuntimeError("no URL today")

    with pytest.raises(RuntimeError, match="no URL today"):
        await page.login(
            _make_provider(),
            callback_scheme="com.example.app.auth",
            authorization=_Broken,
        )
    assert _FakeWebAuth.last.session.cancel_calls == 1


@pytest.mark.asyncio
async def test_a_saved_token_restored_after_logout_publishes_nothing(monkeypatch):
    page = _android_page()
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login
    resume = asyncio.Event()

    async def slow_dehydrate(self, saved_token):
        await resume.wait()

    monkeypatch.setattr(AuthorizationService, "dehydrate_token", slow_dehydrate)

    restore = asyncio.create_task(page.login(_make_provider(), saved_token="t"))
    await _flush()
    page.logout()
    resume.set()
    await restore
    await _flush()

    assert login_events == []


@pytest.mark.asyncio
async def test_a_server_callback_finishing_after_logout_publishes_nothing(
    monkeypatch,
):
    page = _page(web=True)
    login_events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        login_events.append(e)

    page.on_login = on_login

    async def fake_open_popup(self, url):
        return {"opened": True}

    monkeypatch.setattr(
        "flet.controls.services.web_auth.WebAuth._open_popup", fake_open_popup
    )
    resume = asyncio.Event()

    async def slow_request_token(self, code, *, code_verifier=None):
        await resume.wait()

    monkeypatch.setattr(AuthorizationService, "request_token", slow_request_token)

    provider = _make_provider(redirect_url="https://app.example.com/oauth_callback")
    auth = await page.login(provider)
    completion = asyncio.create_task(
        page._authorize_callback({"state": auth.state, "code": "srv-code"})
    )
    await _flush()
    page.logout()  # during the token exchange
    resume.set()
    await completion
    await _flush()

    assert login_events == []
    # The flag logout set for the next login is still set.
    assert page._Page__reauth_after_logout is True


@pytest.mark.asyncio
@pytest.mark.parametrize("code", ["cancelled", "popup_blocked"])
async def test_a_server_callback_popup_that_never_opened_is_reported(monkeypatch, code):
    """The server path's popup goes through WebAuth's prompt; if the user
    cancels it, or it stays blocked, on_login says so: nothing else will."""
    conn = _Conn()
    session = Session(conn)
    page = session.page
    page.web = True
    events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        events.append(e)

    page.on_login = on_login
    opened: list[str] = []

    async def fake_open_popup(self, url):
        opened.append(url)
        return {"error": code, "error_description": "No popup."}

    monkeypatch.setattr(
        "flet.controls.services.web_auth.WebAuth._open_popup", fake_open_popup
    )

    await page.login(_make_provider(redirect_url="https://app.example/oauth_callback"))
    await _flush()

    assert len(conn.oauth_authorize_calls) == 1  # the server path
    assert opened and "redirect_uri=https%3A%2F%2Fapp.example" in opened[0]
    assert [e.error for e in events] == [code]


def _login_events(page) -> list[LoginEvent]:
    """Collects the page's `on_login` events."""
    events: list[LoginEvent] = []

    async def on_login(e: LoginEvent):
        events.append(e)

    page.on_login = on_login
    return events


class TestServerCallbackLogin:
    """`page.login()` on the server-callback path (`/oauth_callback`)."""

    @pytest.mark.asyncio
    async def test_a_callback_without_a_code_fails_the_login(self, monkeypatch):
        """A callback with a valid `state` but no `code` reports
        `missing_authorization_code` and requests no token."""
        page = _page(web=True)
        events = _login_events(page)
        monkeypatch.setattr(
            "flet.controls.services.web_auth.WebAuth._open_popup",
            AsyncMock(return_value={"opened": True}),
        )
        exchanged: list[str] = []

        async def request_token(self, code, *, code_verifier=None):
            exchanged.append(code)

        monkeypatch.setattr(AuthorizationService, "request_token", request_token)
        auth = await page.login(
            _make_provider(redirect_url="https://app.example/oauth_callback")
        )
        await page._authorize_callback({"state": auth.state})
        await _flush()
        assert exchanged == []
        assert [e.error for e in events] == ["missing_authorization_code"]

    @pytest.mark.asyncio
    async def test_a_newer_login_during_the_callback_discards_it(self, monkeypatch):
        """A login started while an older login's callback brings the window to
        front doesn't let that callback finish as the newer login."""
        session = Session(_Conn())
        _sessions.append(session)
        page = session.page
        page.web = False
        page.platform = PagePlatform.WINDOWS  # remote Python: the server path
        events = _login_events(page)
        monkeypatch.setattr(
            "flet.controls.page.UrlLauncher.launch_url",
            AsyncMock(return_value=True),
        )
        release = asyncio.Event()

        async def slow_to_front(self):
            await release.wait()

        monkeypatch.setattr(Window, "to_front", slow_to_front)
        exchanged: list[str] = []

        async def request_token(self, code, *, code_verifier=None):
            exchanged.append(code)

        monkeypatch.setattr(AuthorizationService, "request_token", request_token)
        provider = _make_provider(redirect_url="https://srv.example/oauth_callback")
        older = await page.login(provider)
        callback = asyncio.create_task(
            page._authorize_callback({"state": older.state, "code": "old"})
        )
        await _flush()
        await page.login(provider)
        release.set()
        await callback
        await _flush()
        assert exchanged == []
        assert events == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("superseded_by", ["login", "logout"])
    async def test_a_waiting_popup_prompt_is_cancelled(
        self, monkeypatch, superseded_by
    ):
        """A newer login or a logout closes the "Continue to sign in" prompt of a
        popup still waiting on the user."""
        page = _page(web=True)
        events = _login_events(page)
        opened = asyncio.Event()

        async def open_popup(self, url):
            opened.set()
            await asyncio.Event().wait()  # the prompt waits on the user

        cancels: list[WebAuth] = []

        async def cancel(self):
            cancels.append(self)

        monkeypatch.setattr(WebAuth, "_open_popup", open_popup)
        monkeypatch.setattr(WebAuth, "_cancel", cancel)
        provider = _make_provider(redirect_url="https://app.example/oauth_callback")
        await page.login(provider)
        await opened.wait()
        assert cancels == []
        if superseded_by == "logout":
            page.logout()
        else:
            await page.login(provider)
        await _flush()
        assert len(cancels) == 1
        assert events == []

    @pytest.mark.asyncio
    async def test_served_web_uses_it_for_an_authorization_without_redirect_url(
        self, monkeypatch
    ):
        """A custom `Authorization` whose `get_authorization_data()` takes no
        `redirect_url` builds its own redirect, so a served web app sends it
        through the server callback."""
        page = _page(web=True)
        monkeypatch.setattr(
            "flet.controls.services.web_auth.WebAuth._open_popup",
            AsyncMock(return_value={"opened": True}),
        )

        class OwnRedirectAuthorization(Authorization):
            def __init__(
                self, provider, fetch_user=True, fetch_groups=False, scope=None
            ):
                self.provider = provider

            def get_authorization_data(self):
                return "https://idp.example/a?state=s1&redirect_uri=x", "s1"

            async def request_token(self, code):
                pass

            async def dehydrate_token(self, saved_token):
                pass

            async def get_token(self):
                return None

        await page.login(
            _make_provider(redirect_url=""), authorization=OwnRedirectAuthorization
        )
        await _flush()
        conn = page.session.connection
        assert [c["state"] for c in conn.oauth_authorize_calls] == ["s1"]
