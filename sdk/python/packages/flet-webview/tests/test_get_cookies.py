from types import SimpleNamespace

import pytest

import flet as ft
import flet_webview as fwv


@pytest.fixture
def client(monkeypatch):
    """Records the method calls a WebView sends to the client in `calls`."""
    page = SimpleNamespace(web=False, embedded=False)
    client = SimpleNamespace(page=page, calls=[])

    async def invoke(_control, method_name, arguments=None, timeout=None):
        """Stands in for the round trip to the Flutter client."""
        client.calls.append((method_name, arguments))
        return []

    monkeypatch.setattr(fwv.WebView, "page", property(lambda _control: client.page))
    monkeypatch.setattr(fwv.WebView, "_invoke_method", invoke)
    return client


class TestUrlIsChecked:
    """`WebView.get_cookies()` asks the client only for the URL of one site."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("url", ["http://localhost:65535/", "HTTPS://example.com"])
    async def test_accepted(self, client, url):
        """An `http` or `https` URL reaches the client as it is."""
        await fwv.WebView().get_cookies(url)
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
    async def test_refused(self, client, url):
        """The client isn't asked: Windows would return the cookies of every site."""
        with pytest.raises(ValueError, match="absolute http or https URL"):
            await fwv.WebView().get_cookies(url)
        assert client.calls == []

    @pytest.mark.asyncio
    @pytest.mark.parametrize("port", ["abc", "65536"])
    async def test_invalid_port(self, client, port):
        """An invalid port is a `ValueError` too, not an error of the client."""
        with pytest.raises(ValueError, match=r"[Pp]ort"):
            await fwv.WebView().get_cookies(f"https://example.com:{port}/")
        assert client.calls == []


class TestUnsupportedPlatform:
    """`WebView.get_cookies()` refuses to run where it would leak other cookies."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("where", ["web", "embedded"])
    async def test_refused(self, client, where):
        """A browser and a host app keep their cookies to themselves."""
        setattr(client.page, where, True)
        with pytest.raises(ft.FletUnsupportedPlatformException):
            await fwv.WebView().get_cookies("https://example.com/")
        assert client.calls == []


class TestCookieValueIsHidden:
    """A printed or logged `WebViewCookie` doesn't show its value."""

    def test_repr(self):
        """The value is left out of `repr()`, the name is kept."""
        text = repr(fwv.WebViewCookie("session", "s3cr3t", "example.com"))
        assert "session" in text
        assert "s3cr3t" not in text
