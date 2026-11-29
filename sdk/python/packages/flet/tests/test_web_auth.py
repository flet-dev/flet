"""WebAuth Service — TDD."""

from __future__ import annotations

import asyncio
import re
from typing import Any
from unittest.mock import AsyncMock
from urllib.parse import urlparse
from urllib.request import urlopen

import msgpack
import pytest

from flet.controls.base_control import BaseControl
from flet.controls.context import _context_page
from flet.controls.exceptions import FletUnsupportedPlatformException
from flet.controls.services.web_auth import WebAuth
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
    s = Session(_Conn())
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
    web_auth = WebAuth()
    with pytest.raises(ValueError, match="callback_scheme"):
        await web_auth.start()


@pytest.mark.asyncio
async def test_start_sets_redirect_url_from_scheme(mobile_session):
    web_auth = WebAuth()
    session = await web_auth.start(callback_scheme="com.example.app.auth")
    assert session.redirect_url == "com.example.app.auth://callback"


@pytest.mark.asyncio
async def test_authenticate_returns_callback_url(mobile_session):
    web_auth = WebAuth()
    web_auth._invoke_method = AsyncMock(  # type: ignore[method-assign]
        return_value={
            "callback_url": "com.example.app.auth://callback?code=abc&state=xyz"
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
    assert call.args[1]["redirect_url"] == "com.example.app.auth://callback"


@pytest.mark.asyncio
async def test_start_on_web_uses_oauth_callback_redirect():
    conn = _Conn()
    conn.page_url = "http://127.0.0.1:8550/"
    s = Session(conn)
    _wire(s.get_page_patch())
    s.page.web = True
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        session = await web_auth.start()
        assert session.redirect_url == "http://127.0.0.1:8550/oauth_callback"
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_start_on_web_maps_websocket_page_url_to_http_callback():
    """FastAPI sets page_url from the WebSocket URL (ws://…); OAuth needs http(s)."""
    conn = _Conn()
    conn.page_url = "ws://127.0.0.1:8550"
    s = Session(conn)
    _wire(s.get_page_patch())
    s.page.web = True
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        session = await web_auth.start()
        assert session.redirect_url == "http://127.0.0.1:8550/oauth_callback"
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_start_on_web_maps_wss_page_url_to_https_callback():
    conn = _Conn()
    conn.page_url = "wss://app.example.com/apps/demo"
    conn.page_base_path = "/apps/demo/"
    s = Session(conn)
    _wire(s.get_page_patch())
    s.page.web = True
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        session = await web_auth.start()
        assert session.redirect_url == "https://app.example.com/apps/demo/oauth_callback"
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
async def test_unsupported_on_macos():
    s = _desktop_session(PagePlatform.MACOS)
    token = _context_page.set(s.page)
    try:
        web_auth = WebAuth()
        with pytest.raises(FletUnsupportedPlatformException, match="macOS|Desktop"):
            await web_auth.start()
    finally:
        _context_page.reset(token)


@pytest.mark.asyncio
@pytest.mark.parametrize("platform", [PagePlatform.WINDOWS, PagePlatform.LINUX])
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
        assert parsed.port == 8550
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


@pytest.mark.asyncio
async def test_authenticate_desktop_loopback_captures_callback(monkeypatch):
    s = _desktop_session(PagePlatform.WINDOWS)
    token = _context_page.set(s.page)
    opened: list[str] = []

    def fake_open(url: str) -> None:
        opened.append(url)

    monkeypatch.setattr(
        "flet.controls.services.web_auth.open_in_browser",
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
