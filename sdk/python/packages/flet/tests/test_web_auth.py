"""WebAuth Service — TDD."""

from __future__ import annotations

import asyncio
import contextlib
import re
import socket
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock
from urllib.parse import urlparse
from urllib.request import urlopen

import msgpack
import pytest

from flet.controls.base_control import BaseControl
from flet.controls.context import _context_page
from flet.controls.core.window import Window
from flet.controls.exceptions import FletUnsupportedPlatformException
from flet.controls.services import web_auth as web_auth_module
from flet.controls.services.web_auth import WebAuth, WebAuthError
from flet.controls.services.web_auth_desktop import (
    LoopbackCapture,
    authenticate_loopback,
)
from flet.controls.services.web_auth_web import matches_callback_url
from flet.controls.types import PagePlatform
from flet.messaging.connection import Connection
from flet.messaging.protocol import (
    configure_encode_object_for_msgpack,
    decode_ext_from_msgpack,
)
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub


def _wire(obj: Any) -> Any:
    packed = msgpack.packb(
        obj, default=configure_encode_object_for_msgpack(BaseControl)
    )
    return msgpack.unpackb(
        packed, ext_hook=decode_ext_from_msgpack, strict_map_key=False
    )


class _Conn(Connection):
    def __init__(self):
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.page_name = "/"
        self.messages = []

    def send_message(self, message):
        _wire([message.action, message.body])
        self.messages.append(message)


def _desktop_session(platform: PagePlatform):
    conn = _Conn()
    conn.local_data_transport = True
    s = Session(conn)
    _wire(s.get_page_patch())
    s.page.web = False
    s.page.platform = platform
    return s


@pytest.fixture
def mobile_session():
    s = Session(_Conn())
    _wire(s.get_page_patch())
    s.page.web = False
    s.page.platform = PagePlatform.ANDROID
    token = _context_page.set(s.page)
    yield s
    _context_page.reset(token)


@pytest.mark.asyncio
async def test_start_requires_callback_scheme_on_mobile(mobile_session):
    # No explicit scheme and the build registered none -> ValueError.
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={
            "error": "callback_scheme_unavailable",
            "error_description": "No build-time scheme.",
        }
    )
    with pytest.raises(ValueError, match="callback_scheme"):
        await web_auth.start()


@pytest.mark.asyncio
async def test_start_uses_build_time_scheme_when_no_override(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={"callback_scheme": "com.example.built.auth"}
    )
    session = await web_auth.start()
    assert session.redirect_url == "com.example.built.auth://oauth_callback"
    assert web_auth._invoke_method.await_args.args[0] == (
        "resolve_mobile_callback_scheme"
    )


@pytest.mark.asyncio
async def test_start_override_mismatching_build_scheme_raises(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={"callback_scheme": "com.example.built.auth"}
    )
    with pytest.raises(ValueError, match="does not match"):
        await web_auth.start(callback_scheme="com.example.other.auth")


@pytest.mark.asyncio
async def test_start_sets_redirect_url_from_scheme(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={
            "error": "callback_scheme_unavailable",
            "error_description": "No build-time scheme.",
        }
    )
    session = await web_auth.start(callback_scheme="com.example.app.auth")
    assert session.redirect_url == "com.example.app.auth://oauth_callback"


@pytest.mark.asyncio
async def test_authenticate_returns_callback_url(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={
            "callback_url": "com.example.app.auth://oauth_callback?code=abc&state=xyz"
        }
    )
    session = await web_auth.start(callback_scheme="com.example.app.auth")
    callback = await session.authenticate(
        "https://idp.example/authorize?...", ephemeral=True
    )
    assert "code=abc" in callback
    assert "state=xyz" in callback
    call = web_auth._invoke_method.await_args
    assert call.args[0] == "authenticate"
    assert call.args[1]["ephemeral"] is True
    assert call.args[1]["redirect_url"] == "com.example.app.auth://oauth_callback"


@pytest.mark.asyncio
async def test_start_on_web_uses_dart_derived_static_callback():
    """Dart derives origin + base path; Python no longer derives from page.url."""
    s = _web_session()
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
            return_value={
                "redirect_url": "http://127.0.0.1:8550/web_auth_callback.html"
            }
        )
        session = await web_auth.start()
        assert session.redirect_url == "http://127.0.0.1:8550/web_auth_callback.html"
        assert web_auth._invoke_method.await_args.args[1] == {"web_redirect_url": None}
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_start_on_web_dart_error_raises_webauth_error():
    s = _web_session()
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
            return_value={
                "error": "invalid_redirect_url",
                "error_description": "Override must be same-origin.",
            }
        )
        with pytest.raises(WebAuthError) as exc:
            await web_auth.start(web_redirect_url="https://evil.example/cb")
        assert exc.value.code == "invalid_redirect_url"
    finally:
        _context_page.reset(token)


def _web_session():
    conn = _Conn()
    conn.page_url = "http://127.0.0.1:8550/"
    s = Session(conn)
    _wire(s.get_page_patch())
    s.page.web = True
    return s


@pytest.mark.asyncio
async def test_web_start_uses_dart_redirect_and_override():
    s = _web_session()
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
            return_value={"redirect_url": "https://app.example/custom/cb.html"}
        )
        session = await web_auth.start(
            web_redirect_url="https://app.example/custom/cb.html"
        )
        assert session.redirect_url == "https://app.example/custom/cb.html"
        args = web_auth._invoke_method.await_args
        assert args.args[0] == "resolve_web_redirect_url"
        assert args.args[1]["web_redirect_url"] == "https://app.example/custom/cb.html"
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_web_start_embedded_raises():
    s = _web_session()
    s.page.embedded = True
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        web_auth._invoke_method = AsyncMock(return_value={})  # type: ignore[method-assign]
        with pytest.raises(Exception, match="embedded"):
            await web_auth.start()
        web_auth._invoke_method.assert_not_awaited()
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
@pytest.mark.parametrize("platform", [PagePlatform.ANDROID, PagePlatform.IOS])
async def test_mobile_start_embedded_raises(mobile_session, platform):
    # The callback scheme and the one pending native session are the host's.
    mobile_session.page.platform = platform
    mobile_session.page.embedded = True
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={"callback_scheme": "com.example.host.auth"}
    )
    with pytest.raises(FletUnsupportedPlatformException, match="embedded"):
        await web_auth.start(callback_scheme="com.example.host.auth")
    web_auth._invoke_method.assert_not_awaited()


@pytest.mark.asyncio
async def test_desktop_start_embedded_uses_its_own_loopback():
    s = _desktop_session(PagePlatform.MACOS)
    s.page.embedded = True
    token = _context_page.set(s.page)
    try:
        session = await WebAuth().start()
        assert urlparse(session.redirect_url).hostname == "127.0.0.1"
        await session.cancel()
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_authenticate_raises_webauth_error_with_code(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={"error": "popup_blocked", "error_description": "Blocked."}
    )
    session = await web_auth.start(callback_scheme="com.example.app.auth")
    with pytest.raises(WebAuthError) as exc:
        await session.authenticate("https://idp.example/authorize")
    assert exc.value.code == "popup_blocked"


@pytest.mark.asyncio
async def test_authenticate_raises_no_browser_code(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={
            "error": "no_browser",
            "error_description": "No web browser is installed on this device.",
        }
    )
    session = await web_auth.start(callback_scheme="com.example.app.auth")
    with pytest.raises(WebAuthError) as exc:
        await session.authenticate("https://idp.example/authorize")
    assert exc.value.code == "no_browser"


def test_matches_callback_url():
    redirect = "https://app.example/web_auth_callback.html"
    assert matches_callback_url(
        "https://app.example/web_auth_callback.html?code=1&state=s",
        redirect,
        {"state": "s"},
    )
    assert matches_callback_url(
        "https://app.example/web_auth_callback.html#state=s&code=1",
        redirect,
        {"state": "s"},
    )
    assert not matches_callback_url(
        "https://app.example/web_auth_callback.html?code=1&state=other",
        redirect,
        {"state": "s"},
    )
    assert not matches_callback_url(
        "https://evil.example/web_auth_callback.html?state=s",
        redirect,
        {"state": "s"},
    )
    assert not matches_callback_url(
        "https://app.example/other.html?state=s", redirect, {"state": "s"}
    )
    assert matches_callback_url(
        "https://app.example/web_auth_callback.html?anything=1", redirect, None
    )


@pytest.mark.parametrize(
    "served_as",
    [
        "/web_auth_callback",  # "clean URLs": Cloudflare, Vercel, Netlify
        "/web_auth_callback/",
        "/web_auth_callback.html/",
    ],
)
def test_matches_callback_url_on_hosts_with_clean_urls(served_as):
    redirect = "https://app.example/web_auth_callback.html"
    assert matches_callback_url(
        f"https://app.example{served_as}?fb_code=c&nonce=n", redirect, {"nonce": "n"}
    )
    under = "https://app.example/my-app/web_auth_callback.html"
    assert matches_callback_url(
        f"https://app.example/my-app{served_as}?state=s", under, {"state": "s"}
    )
    assert not matches_callback_url(
        f"https://app.example/other{served_as}?state=s", under, {"state": "s"}
    )
    assert not matches_callback_url(
        "https://app.example/web_auth_callback_x?state=s", redirect, {"state": "s"}
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "platform",
    [PagePlatform.WINDOWS, PagePlatform.LINUX, PagePlatform.MACOS],
)
async def test_start_on_desktop_uses_loopback_callback(platform):
    s = _desktop_session(platform)
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        session = await web_auth.start()
        parsed = urlparse(session.redirect_url)
        assert parsed.scheme == "http"
        assert parsed.hostname == "127.0.0.1"
        assert parsed.path == "/oauth_callback"
        assert parsed.port and parsed.port != 8550  # ephemeral by default
        await session.cancel()
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_start_on_desktop_optional_loopback_port():
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        session = await web_auth.start(loopback_port=8765)
        assert session.redirect_url == "http://127.0.0.1:8765/oauth_callback"
        await session.cancel()
    finally:
        _context_page.reset(token)


def test_static_callback_page_is_neutral_and_present():
    here = Path(__file__).resolve()
    roots = [p for p in here.parents if (p / "client" / "web").is_dir()]
    assert roots, "repo root not found from test file"
    root = roots[0]
    template_copy = (
        "sdk/python/templates/build/{{cookiecutter.out_dir}}/web/web_auth_callback.html"
    )
    # The two committed copies. `flet_web/web` is built from `client/web`
    # and isn't in a clean checkout, so it's checked only when built.
    copies = [
        root / "client" / "web" / "web_auth_callback.html",
        root / template_copy,
    ]
    built = (
        root / "sdk/python/packages/flet-web/src/flet_web/web/web_auth_callback.html"
    )
    if built.parent.is_dir():
        copies.append(built)
    for copy in copies:
        assert copy.is_file(), copy
        text = copy.read_text(encoding="utf-8")
        assert "You can close this window and return to the app." in text
        assert "successfully signed in" not in text.lower()
        assert "flet_web_auth" in text


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_port", [0, -1, 65536, 70000])
async def test_desktop_start_rejects_out_of_range_loopback_port(bad_port):
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    try:
        with pytest.raises(ValueError, match="loopback_port"):
            await WebAuth().start(loopback_port=bad_port)
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_desktop_cancel_before_authenticate_fails_cancelled():
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        session = await web_auth.start()
        await session.cancel()
        with pytest.raises(WebAuthError) as exc:
            await session.authenticate("https://idp.example/authorize")
        assert exc.value.code == "cancelled"
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_loopback_ignores_wrong_expect_and_idle_connection(monkeypatch):
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    opened: list[str] = []
    monkeypatch.setattr(
        "flet.controls.services.web_auth._open_loopback_url",
        lambda url: opened.append(url),
    )
    idle: socket.socket | None = None
    try:
        web_auth = WebAuth()
        session = await web_auth.start()
        parsed = urlparse(session.redirect_url)
        assert parsed.port
        idle = socket.create_connection(("127.0.0.1", parsed.port), timeout=5)

        async def hit(url: str) -> None:
            await asyncio.to_thread(urlopen, url, timeout=5)

        async def callbacks() -> None:
            await asyncio.sleep(0.05)
            # Wrong state: 404, listener keeps waiting.
            with contextlib.suppress(Exception):
                await hit(f"{session.redirect_url}?code=bad&state=wrong")
            await hit(f"{session.redirect_url}?code=good&state=good")

        task = asyncio.create_task(callbacks())
        callback = await session.authenticate(
            "https://idp.example/authorize",
            timeout=10,
            expect={"state": "good"},
        )
        await session.finish()  # answers the browser, still waiting
        await task
        assert "code=good" in callback
        assert opened == ["https://idp.example/authorize"]
    finally:
        if idle is not None:
            idle.close()
        _context_page.reset(token)


def _bindable(port: int) -> bool:
    """Whether the port can be listened on again, as asyncio would."""
    probe = socket.socket()
    probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        probe.close()


@pytest.mark.asyncio
async def test_two_desktop_sessions_at_once_each_get_their_own(monkeypatch):
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    monkeypatch.setattr(
        "flet.controls.services.web_auth._open_loopback_url", lambda url: None
    )
    try:
        first = await WebAuth().start()
        second = await WebAuth().start()
        assert first.redirect_url != second.redirect_url

        async def answer(session, value: str) -> None:
            await asyncio.sleep(0.05)
            await asyncio.to_thread(
                urlopen, f"{session.redirect_url}?code={value}&state={value}", timeout=5
            )

        async def sign_in(session, url, state):
            callback = await session.authenticate(url, expect={"state": state})
            await session.finish()  # answers the browser, still waiting
            return callback

        results = await asyncio.gather(
            sign_in(first, "https://idp.example/a", "a"),
            sign_in(second, "https://idp.example/b", "b"),
            answer(second, "b"),
            answer(first, "a"),
        )
        assert "code=a" in results[0]
        assert "code=b" in results[1]
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
@pytest.mark.parametrize("ending", ["timeout", "cancel", "wait_for", "unused"])
async def test_a_pinned_port_is_free_again_however_the_session_ends(
    monkeypatch, ending
):
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    monkeypatch.setattr(
        "flet.controls.services.web_auth._open_loopback_url", lambda url: None
    )
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    try:
        session = await WebAuth().start(loopback_port=port)
        assert not _bindable(port)
        if ending == "timeout":
            with pytest.raises(WebAuthError) as exc:
                await session.authenticate("https://idp.example/a", timeout=0.2)
            assert exc.value.code == "timeout"
        elif ending == "cancel":
            waiting = asyncio.create_task(
                session.authenticate("https://idp.example/a", timeout=10)
            )
            await asyncio.sleep(0.05)
            await session.cancel()
            with pytest.raises(WebAuthError) as exc:
                await waiting
            assert exc.value.code == "cancelled"
        elif ending == "wait_for":
            with pytest.raises(asyncio.TimeoutError):
                await asyncio.wait_for(
                    session.authenticate("https://idp.example/a", timeout=10), 0.2
                )
        else:
            await session.cancel()  # started, never used
        assert _bindable(port)

        # And a new sign-in on the same port works.
        again = await WebAuth().start(loopback_port=port)

        async def answer() -> None:
            await asyncio.sleep(0.05)
            await asyncio.to_thread(
                urlopen, f"{again.redirect_url}?code=ok&state=s", timeout=5
            )

        async def sign_in():
            callback = await again.authenticate(
                "https://idp.example/b", expect={"state": "s"}
            )
            await again.finish()  # answers the browser, still waiting
            return callback

        callback, _ = await asyncio.gather(
            sign_in(),
            answer(),
        )
        assert "code=ok" in callback
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_authenticate_desktop_loopback_captures_callback(monkeypatch):
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    opened: list[str] = []

    def fake_open(url: str) -> None:
        opened.append(url)

    monkeypatch.setattr(
        "flet.controls.services.web_auth._open_loopback_url",
        fake_open,
    )
    try:
        web_auth = WebAuth()
        session = await web_auth.start()
        redirect = session.redirect_url
        auth_url = "https://idp.example/authorize?x=1"

        async def hit_callback() -> None:
            await asyncio.sleep(0.05)
            await asyncio.to_thread(
                urlopen, f"{redirect}?code=abc&state=xyz", timeout=5
            )

        task = asyncio.create_task(hit_callback())
        callback = await session.authenticate(auth_url, timeout=10)
        await session.finish()  # answers the browser, still waiting
        await task
        assert opened == [auth_url]
        assert "code=abc" in callback
        assert "state=xyz" in callback
        assert callback.startswith("http://127.0.0.1:")
        assert "/oauth_callback?" in callback or re.search(
            r"/oauth_callback\?", callback
        )
    finally:
        _context_page.reset(token)


@pytest.mark.parametrize(
    "callback, redirect, ok",
    [
        ("https://app.example/cb.html?s=1", "https://app.example:443/cb.html", True),
        ("http://app.example:80/cb.html?s=1", "http://app.example/cb.html", True),
        ("https://app.example:8443/cb.html?s=1", "https://app.example/cb.html", False),
    ],
)
def test_matches_callback_url_compares_effective_ports(callback, redirect, ok):
    # A browser drops an explicit default port from the callback it posts.
    assert matches_callback_url(callback, redirect, {"s": "1"}) is ok


@pytest.mark.asyncio
async def test_only_the_waiting_session_cancels_the_client(mobile_session):
    """The client's cancel isn't per session: an unused or finished session
    must not end another's sign-in."""
    calls: list[str] = []
    release = asyncio.Event()

    async def invoke(name, args=None, **kwargs):
        calls.append(name)
        if name == "authenticate":
            await release.wait()
            return {"callback_url": "com.example.app.auth://oauth_callback?s=a"}
        return {}

    web_auth = WebAuth()
    web_auth._invoke_method = invoke  # type: ignore[method-assign]
    a = await web_auth.start(callback_scheme="com.example.app.auth")
    b = await web_auth.start(callback_scheme="com.example.app.auth")

    waiting = asyncio.create_task(a.authenticate("https://idp.example/a"))
    await asyncio.sleep(0)
    await b.cancel()  # never used
    assert "cancel" not in calls

    release.set()
    assert (await waiting).endswith("?s=a")
    await a.cancel()  # finished
    assert "cancel" not in calls

    c = await web_auth.start(callback_scheme="com.example.app.auth")
    release.clear()
    waiting = asyncio.create_task(c.authenticate("https://idp.example/c"))
    await asyncio.sleep(0)
    await c.cancel()  # the one waiting
    assert calls.count("cancel") == 1
    release.set()
    with contextlib.suppress(Exception):
        await waiting


# --- finish(): what the desktop browser shows ---------------------------------


def _raw_get(url: str) -> tuple[int, dict[str, str], str]:
    """A GET that doesn't follow redirects: (status, headers, body)."""
    import http.client

    parsed = urlparse(url)
    conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=10)
    try:
        target = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        conn.request("GET", target)
        response = conn.getresponse()
        return (
            response.status,
            {k.lower(): v for k, v in response.getheaders()},
            response.read().decode("utf-8"),
        )
    finally:
        conn.close()


async def _signed_in(session, finish=None):
    """Signs in on a real loopback; returns what the browser got back."""
    browser = asyncio.create_task(
        asyncio.to_thread(_raw_get, f"{session.redirect_url}?code=c&state=s")
    )
    callback = await session.authenticate(
        "https://idp.example/a", timeout=10, expect={"state": "s"}
    )
    assert "code=c" in callback
    # The browser is still waiting: the app hasn't said how it went.
    await asyncio.sleep(0.1)
    assert not browser.done()
    if finish is not None:
        await finish(session)
    return await browser


@pytest.fixture
def desktop(monkeypatch):
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    monkeypatch.setattr(
        "flet.controls.services.web_auth._open_loopback_url", lambda url: None
    )
    yield s
    _context_page.reset(token)


@pytest.mark.asyncio
async def test_finish_shows_the_page_the_app_gives(desktop):
    session = await WebAuth().start()
    status, headers, body = await _signed_in(
        session, lambda s: s.finish(html="<h1>Welcome, Ada</h1>")
    )
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert body == "<h1>Welcome, Ada</h1>"


@pytest.mark.asyncio
async def test_finish_can_send_the_browser_elsewhere(desktop):
    session = await WebAuth().start()
    status, headers, _ = await _signed_in(
        session, lambda s: s.finish(url="https://app.example/signed-in")
    )
    assert status == 302
    assert headers["location"] == "https://app.example/signed-in"


@pytest.mark.asyncio
async def test_without_finish_the_browser_gets_the_neutral_page(desktop, monkeypatch):
    monkeypatch.setattr(
        "flet.controls.services.web_auth_desktop._FINISH_TIMEOUT_SECONDS", 0.3
    )
    session = await WebAuth().start()
    status, _, body = await _signed_in(session)
    assert status == 200
    assert "You can close this window and return to the app." in body


@pytest.mark.asyncio
async def test_cancel_answers_a_waiting_browser_at_once(desktop):
    session = await WebAuth().start()
    status, _, body = await _signed_in(session, lambda s: s.cancel())
    assert status == 200
    assert "return to the app" in body


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kwargs",
    [
        {"url": "javascript:alert(1)"},
        {"url": "/relative"},
        {"url": "https://app.example/\r\nSet-Cookie: x=1"},
        {"html": "<p/>", "url": "https://app.example/"},
    ],
)
async def test_finish_refuses_what_it_cannot_answer_with(desktop, kwargs):
    session = await WebAuth().start()
    with pytest.raises(ValueError):
        await session.finish(**kwargs)
    await session.cancel()


@pytest.mark.asyncio
async def test_finish_does_nothing_on_mobile(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(return_value={})  # type: ignore[method-assign]
    session = await web_auth.start(callback_scheme="com.example.app.auth")
    await session.finish(html="<p>ok</p>")
    calls = [c.args[0] for c in web_auth._invoke_method.await_args_list]
    assert "cancel" not in calls and "authenticate" not in calls


class TestLoopbackCallbacks:
    """What the desktop loopback accepts as the sign-in's callback."""

    @pytest.mark.asyncio
    async def test_a_callback_before_authenticate_is_matched_against_its_filter(self):
        """A request that arrives before `authenticate()` waits for its `expect`
        filter: a wrong `state` is refused, and the right one completes."""
        loopback = await LoopbackCapture.bind()
        early = asyncio.create_task(
            asyncio.to_thread(_raw_get, f"{loopback.redirect_url}?code=x&state=wrong")
        )
        await asyncio.sleep(0.3)
        browser: list[asyncio.Task] = []

        def open_browser(url):
            browser.append(
                asyncio.get_running_loop().create_task(
                    asyncio.to_thread(
                        _raw_get, f"{loopback.redirect_url}?code=y&state=right"
                    )
                )
            )

        try:
            result = await authenticate_loopback(
                url="https://idp.example/a",
                loopback=loopback,
                timeout=10,
                open_browser=open_browser,
                expect={"state": "right"},
            )
        finally:
            loopback.finish()
        assert "state=right" in result["callback_url"]
        assert (await early)[0] == 404
        await browser[0]

    def test_an_expected_blank_value_matches(self):
        """An `expect` entry with an empty value matches `?key=`, not a missing
        key."""
        redirect = "http://127.0.0.1:1/cb"
        assert matches_callback_url(f"{redirect}?ticket=&x=1", redirect, {"ticket": ""})
        assert not matches_callback_url(f"{redirect}?x=1", redirect, {"ticket": ""})


class TestWindowToFront:
    """The desktop window after a loopback sign-in."""

    @pytest.mark.asyncio
    async def test_a_direct_sign_in_brings_the_window_to_front(
        self, desktop, monkeypatch
    ):
        """A `WebAuth` sign-in that isn't `page.login()` still brings the app window
        back in front of the browser."""
        fronted = asyncio.Event()

        async def to_front(self):
            fronted.set()

        monkeypatch.setattr(Window, "to_front", to_front)
        session = await WebAuth().start()
        await _signed_in(session, lambda s: s.finish())
        await asyncio.wait_for(fronted.wait(), 2)


class TestBoundedCancel:
    """Cancelling on a client that doesn't answer."""

    @pytest.mark.asyncio
    async def test_a_timeout_reaches_the_caller(self, mobile_session, monkeypatch):
        """When the client never answers the cancel a timeout sends,
        `authenticate()` still raises `timeout` promptly."""
        monkeypatch.setattr(web_auth_module, "_CLIENT_REPLY_TIMEOUT_SECONDS", 0.2)
        web_auth = WebAuth()

        async def never_answers(*args, **kwargs):
            await asyncio.Event().wait()

        async def times_out(**kwargs):
            raise asyncio.TimeoutError

        web_auth._invoke_method = never_answers  # type: ignore[method-assign]
        web_auth._authenticate = times_out  # type: ignore[method-assign]
        session = web_auth_module.WebAuthSession(
            redirect_url="app.auth://oauth_callback",
            _web_auth=web_auth,
            _callback_scheme="app.auth",
        )
        with pytest.raises(WebAuthError) as info:
            await asyncio.wait_for(
                session.authenticate("https://idp.example/a", timeout=0.05), 5
            )
        assert info.value.code == "timeout"
