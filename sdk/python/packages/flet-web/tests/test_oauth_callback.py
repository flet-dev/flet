"""Tests that a sign-in through `/oauth_callback` is completed by its own browser."""

from http.cookies import SimpleCookie

import msgpack
import pytest
from fastapi.testclient import TestClient

import flet_web.fastapi as flet_fastapi

PUBLIC = "https://app.example.com/oauth_callback"
CALLBACK = "/oauth_callback?state=s1&code=c1"


@pytest.fixture
def start():
    """Connects a client, starts a sign-in and returns what the test needs."""
    pages = []

    async def main(page):
        pages.append(page)

    with TestClient(flet_fastapi.app(main)) as client:
        sockets = []

        def _start(redirect_url=PUBLIC, ip="203.0.113.5", web=True, **attrs):
            socket = client.websocket_connect("/ws")
            socket.scope["client"] = [ip, 50000]
            socket.__enter__()
            sockets.append(socket)
            page = {"route": "/", "web": web}
            body = {"session_id": "", "page_name": "", "page": page}
            socket.send_bytes(b"\x00" + msgpack.packb([1, body]))
            socket.receive_bytes()

            completed = []

            async def callback(data):
                completed.append(data["code"])

            page = pages[-1]
            object.__setattr__(page, "_authorize_callback", callback)
            page.session.connection.oauth_authorize(
                {"state": "s1", "redirectUrl": redirect_url, **attrs}
            )
            jar = SimpleCookie()
            for name, value in socket.extra_headers or []:
                if name == b"set-cookie":
                    jar.load(value.decode())
            return completed, jar.get("flet_browser_id")

        client.cookies.clear()
        yield client, _start
        for socket in sockets:
            socket.__exit__(None, None, None)


def _get(client, cookie=None, method="GET"):
    client.cookies.clear()
    headers = (
        {"cookie": f"flet_browser_id={cookie}".encode("latin-1")} if cookie else {}
    )
    return client.request(method, CALLBACK, headers=headers, follow_redirects=False)


def test_the_browser_that_started_it_completes_a_sign_in(start):
    client, begin = start
    completed, cookie = begin()
    assert cookie["httponly"] and cookie["samesite"] == "Lax"
    assert _get(client, cookie.value).status_code == 200
    assert completed == ["c1"]


@pytest.mark.parametrize("cookie", [None, "another-browser", "\xe9"])
def test_another_browser_is_refused(start, cookie):
    client, begin = start
    completed, _ = begin()
    assert _get(client, cookie).status_code == 400
    assert completed == []


def test_another_browser_is_refused_before_the_redirect_to_the_page(start):
    client, begin = start
    _, cookie = begin(completePageUrl="https://app.example.com/")
    refused = _get(client)
    assert refused.status_code == 400 and "location" not in refused.headers

    _, cookie = begin(completePageUrl="https://app.example.com/")
    assert _get(client, cookie.value).headers["location"] == "https://app.example.com/"


def test_a_local_app_may_redirect_to_its_other_name(start):
    """`ft.run()` opens 127.0.0.1, and the redirect URL often says localhost."""
    client, begin = start
    completed, _ = begin("http://localhost:8550/oauth_callback", ip="127.0.0.1")
    assert _get(client).status_code == 200
    assert completed == ["c1"]


@pytest.mark.parametrize(
    ("redirect_url", "ip"),
    [
        (PUBLIC, "127.0.0.1"),  # behind a proxy on the same machine
        ("http://localhost:8550/oauth_callback", "192.168.1.7"),
        (None, "127.0.0.1"),
    ],
)
def test_being_local_takes_both_ends(start, redirect_url, ip):
    client, begin = start
    completed, _ = begin(redirect_url, ip=ip)
    assert _get(client).status_code == 400
    assert completed == []


def test_a_desktop_client_of_a_remote_app_asks_first(start):
    client, begin = start
    completed, _ = begin(web=False)
    for _ in range(2):
        page = _get(client)
        assert page.status_code == 200 and '<form method="post">' in page.text
        assert page.headers["content-security-policy"] == "frame-ancestors 'none'"
    assert completed == []
    assert _get(client, method="POST").status_code == 200
    assert completed == ["c1"]
    assert _get(client, method="POST").status_code == 400


def test_posting_does_not_replace_the_cookie(start):
    client, begin = start
    completed, _ = begin()
    assert _get(client, method="POST").status_code == 400
    assert completed == []


def test_a_browser_keeps_its_id(start):
    """Tabs share it, so opening another doesn't break a sign-in under way."""
    client, begin = start
    _, cookie = begin()
    client.cookies.set("flet_browser_id", cookie.value)
    completed, again = begin()
    assert again is None
    assert _get(client, cookie.value).status_code == 200
    assert completed == ["c1"]
