"""Tests that a sign-in through `/oauth_callback` is completed by its own browser."""

import re
from http.cookies import SimpleCookie

import msgpack
import pytest
from fastapi.testclient import TestClient

import flet_web.fastapi as flet_fastapi
from flet_web.fastapi import flet_static_files as static_files

PUBLIC = "https://app.example.com/oauth_callback"
CALLBACK = "/oauth_callback?state=s1&code=c1"


@pytest.fixture
def start(monkeypatch, tmp_path):
    """Connects a client, starts a sign-in and returns what the test needs."""
    (tmp_path / "index.html").write_text("<html><head></head></html>")
    (tmp_path / "manifest.json").write_text("{}")
    monkeypatch.setattr(static_files, "get_package_web_dir", lambda: str(tmp_path))

    pages = []

    async def main(page):
        pages.append(page)

    with TestClient(flet_fastapi.app(main)) as client:
        sockets = []

        def _start(
            redirect_url=PUBLIC, ip="203.0.113.5", web=True, headers=None, **attrs
        ):
            socket = client.websocket_connect("/ws", headers=headers or {})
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
            return completed, next(iter(jar.values()), None)

        client.cookies.clear()
        yield client, _start
        for socket in sockets:
            socket.__exit__(None, None, None)


def _get(client, cookie=None, method="GET", name="flet_browser_id", url=CALLBACK, **kw):
    client.cookies.clear()
    headers = {"cookie": f"{name}={cookie}".encode("latin-1")} if cookie else {}
    return client.request(method, url, headers=headers, follow_redirects=False, **kw)


def _token(page):
    return re.search(r'name="flet_confirm" value="([^"]+)"', page.text)[1]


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
    answer = {"flet_confirm": _token(page)}
    assert _get(client, method="POST", data=answer).status_code == 200
    assert completed == ["c1"]
    assert _get(client, method="POST", data=answer).status_code == 400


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


def test_only_the_button_answers_the_question(start):
    """A provider's form answered with a 307 redirect posts here too."""
    client, begin = start
    completed, _ = begin(web=False)
    for data in (
        None,
        {"user": "u"},
        {"flet_confirm": ""},
        {"flet_confirm": "x" * 5000},
    ):
        page = _get(client, method="POST", data=data)
        assert page.status_code == 200 and "Finish signing in?" in page.text
    # A value from a page shown for another code, or shown before the last one.
    other = _get(client, url="/oauth_callback?state=s1&code=c0")
    for old in (page, other):
        page = _get(client, method="POST", data={"flet_confirm": _token(old)})
        assert "Finish signing in?" in page.text
    assert completed == []
    assert _get(client, method="POST", data={"flet_confirm": _token(page)}).is_success
    assert completed == ["c1"]


def test_a_desktop_client_is_not_sent_to_a_page(start):
    client, begin = start
    completed, _ = begin(web=False, completePageUrl="https://app.example.com/")
    answer = {"flet_confirm": _token(_get(client))}
    assert _get(client, method="POST", data=answer).status_code == 200
    assert completed == ["c1"]


@pytest.mark.parametrize(
    ("origin", "redirect_url", "ip"),
    [
        ("https://other.example.com", PUBLIC, "203.0.113.5"),
        ("https://other.example", "http://localhost:8550/oauth_callback", "127.0.0.1"),
        ("null", PUBLIC, "203.0.113.5"),
    ],
)
@pytest.mark.parametrize("web", [True, False])
def test_a_page_of_another_site_cannot_start_a_sign_in(
    start, origin, redirect_url, ip, web
):
    client, begin = start
    completed, cookie = begin(redirect_url, ip=ip, web=web, headers={"origin": origin})
    name = cookie.key
    assert _get(client, cookie.value, name=name).status_code == 400
    assert completed == []


@pytest.mark.parametrize("origin", ["http://127.0.0.1:8550", "http://localhost:9000"])
def test_a_local_apps_page_starts_a_sign_in(start, origin):
    client, begin = start
    url = "http://localhost:8550/oauth_callback"
    completed, _ = begin(url, ip="127.0.0.1", headers={"origin": origin})
    assert _get(client).status_code == 200
    assert completed == ["c1"]


def test_over_https_no_other_host_can_set_the_id(start):
    """Also behind a proxy that passes requests on over http."""
    client, begin = start
    headers = {"origin": "https://app.example.com", "cookie": "flet_browser_id=x"}
    completed, cookie = begin(headers=headers)
    assert cookie.key == "__Host-flet_browser_id"
    assert cookie["secure"] and cookie["path"] == "/" and not cookie["domain"]
    assert _get(client, "x").status_code == 400

    completed, cookie = begin(headers=headers)
    assert _get(client, cookie.value, name=cookie.key).status_code == 200
    assert completed == ["c1"]


def test_the_page_gives_the_id_so_all_tabs_share_it(start):
    client, begin = start
    page = client.get("/", headers={"accept": "text/html"})
    assert page.headers["cache-control"] == "private, no-cache"
    cookie = SimpleCookie(page.headers["set-cookie"])["flet_browser_id"]
    assert client.cookies["flet_browser_id"] == cookie.value

    completed, issued = begin()
    assert issued is None
    assert _get(client, cookie.value).status_code == 200
    assert completed == ["c1"]


def test_only_pages_give_an_id_and_only_once(start):
    client, _ = start
    page = {"accept": "text/html"}
    assert "set-cookie" not in client.get("/", headers={"accept": "*/*"}).headers
    assert "set-cookie" not in client.get("/nothing.png", headers=page).headers
    https = client.get("/", headers=page | {"x-forwarded-proto": "https"})
    assert https.headers["set-cookie"].startswith("__Host-flet_browser_id=")
    client.cookies.clear()
    tag = client.get("/", headers=page).headers["etag"]
    again = client.get("/", headers=page | {"if-none-match": tag})
    assert again.status_code == 304
    assert "set-cookie" not in again.headers and "cache-control" not in again.headers
