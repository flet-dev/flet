from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

import flet as ft
import flet_webview as fwv


@pytest.fixture
def client(monkeypatch):
    """Answers a WebView's method calls with `cookies` and records them in `calls`."""
    page = SimpleNamespace(web=False, embedded=False)
    client = SimpleNamespace(page=page, cookies=[], calls=[])

    async def invoke(_control, method_name, arguments=None, timeout=None):
        """Stands in for the round trip to the Flutter client."""
        client.calls.append((method_name, arguments))
        return client.cookies

    monkeypatch.setattr(fwv.WebView, "page", property(lambda _control: client.page))
    monkeypatch.setattr(fwv.WebView, "_invoke_method", invoke)
    return client


class TestGetCookies:
    """`WebView.get_cookies()` returns the cookies of one site."""

    @pytest.mark.asyncio
    async def test_returns_what_the_client_reports(self, client):
        """Attributes the platform doesn't report stay `None`."""
        expires = datetime(2030, 1, 1, tzinfo=timezone.utc)
        session = {
            "name": "session",
            "value": "secret",
            "domain": ".example.com",
            "path": "/account",
            "expires": expires,
            "is_secure": False,
            "is_http_only": True,
        }
        bare = {
            "name": "theme",
            "value": "dark",
            "domain": "example.com",
            "path": "/",
            "expires": None,
            "is_secure": None,
            "is_http_only": None,
        }
        client.cookies = [session, bare]

        cookies = await fwv.WebView().get_cookies("https://example.com/account")

        assert client.calls == [("get_cookies", {"url": "https://example.com/account"})]
        assert cookies == [
            fwv.WebViewCookie(**session),
            fwv.WebViewCookie("theme", "dark", "example.com"),
        ]
        assert "secret" not in repr(cookies)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("url", ["http://localhost:65535/", "HTTPS://example.com"])
    async def test_asks_for_the_given_url(self, client, url):
        """Any `http` or `https` URL reaches the client as it is."""
        assert await fwv.WebView().get_cookies(url) == []
        assert client.calls == [("get_cookies", {"url": url})]

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "url",
        [
            "",
            "example.com",
            "/account",
            "https://",
            "ftp://example.com/",
            "https://bad host.example/",
            "https://example.com/\naccount",
            "https://example.com/\x7f",
            "https://example.com\\@example.net/",
        ],
    )
    async def test_refuses_a_url_without_a_site(self, client, url):
        """The client isn't asked: Windows would return the cookies of every site."""
        with pytest.raises(ValueError, match="absolute http or https URL"):
            await fwv.WebView().get_cookies(url)
        assert client.calls == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("port", ["abc", "65536"])
    async def test_refuses_an_invalid_port(self, client, port):
        """An invalid port is a `ValueError` too, not an error of the client."""
        with pytest.raises(ValueError, match=r"[Pp]ort"):
            await fwv.WebView().get_cookies(f"https://example.com:{port}/")
        assert client.calls == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("where", ["web", "embedded"])
    async def test_is_not_supported_there(self, client, where):
        """A browser and a host app keep their cookies to themselves."""
        setattr(client.page, where, True)
        with pytest.raises(ft.FletUnsupportedPlatformException):
            await fwv.WebView().get_cookies("https://example.com/")
        assert client.calls == []
