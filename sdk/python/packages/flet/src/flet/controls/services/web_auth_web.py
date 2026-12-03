from collections.abc import Mapping
from urllib.parse import parse_qs, urlparse

# Static BroadcastChannel page (no server OAuth state). Served from the web
# client assets for both FastAPI-hosted and flet build web apps.
WEB_AUTH_CALLBACK_PATH = "/web_auth_callback.html"


def _page_path(path: str) -> str:
    """A page's path as hosts with "clean URLs" may serve it: without a
    trailing slash or ``.html``. Such a host sends
    ``/web_auth_callback.html?…`` on to ``/web_auth_callback?…``."""
    page = path.rstrip("/")
    return page.removesuffix(".html")


def matches_callback_url(
    callback_url: str | None,
    redirect_url: str,
    expect: Mapping[str, str] | None = None,
) -> bool:
    """Whether ``callback_url`` is the callback ``redirect_url`` waits for.

    Scheme, host, port and path must equal the redirect URL's, the path
    with or without ``.html`` and a trailing slash. Every
    ``expect`` entry must be present with exactly that value, looked up in
    the callback's query string first and then its fragment.
    """
    if not callback_url:
        return False
    try:
        callback = urlparse(callback_url)
        redirect = urlparse(redirect_url)
        if (
            callback.scheme.lower() != redirect.scheme.lower()
            or (callback.hostname or "").lower() != (redirect.hostname or "").lower()
            or callback.port != redirect.port
            or _page_path(callback.path) != _page_path(redirect.path)
        ):
            return False
        if expect:
            query = parse_qs(callback.query)
            fragment = parse_qs(callback.fragment)
            for key, value in expect.items():
                values = query.get(key, fragment.get(key))
                if not values or values[0] != value:
                    return False
        return True
    except Exception:
        return False
