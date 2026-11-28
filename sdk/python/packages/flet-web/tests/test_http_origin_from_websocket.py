"""page.url must be HTTP(S) even though the transport URL is ws(s)."""

from flet_web.fastapi.flet_app import _http_origin_from_websocket_url


def test_ws_to_http():
    assert (
        _http_origin_from_websocket_url("ws://127.0.0.1:8550/ws")
        == "http://127.0.0.1:8550"
    )


def test_wss_to_https_with_mount_path():
    assert (
        _http_origin_from_websocket_url("wss://app.example.com/apps/demo/ws")
        == "https://app.example.com/apps/demo"
    )


def test_already_http_unchanged():
    assert (
        _http_origin_from_websocket_url("http://127.0.0.1:8550/")
        == "http://127.0.0.1:8550"
    )
