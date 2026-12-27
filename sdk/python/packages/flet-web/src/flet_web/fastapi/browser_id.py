"""The cookie that tells one browser from another, so the browser that started a
sign-in through `/oauth_callback` is the one that completes it."""

import secrets
from collections.abc import Mapping

BROWSER_ID_COOKIE = "flet_browser_id"
SECURE_BROWSER_ID_COOKIE = "__Host-flet_browser_id"
"""Its name over https: browsers let no other host set a cookie named like this."""


def browser_id_cookie_name(scheme: str, headers: Mapping[str, str]) -> str:
    """
    The cookie's name for the address the browser has open.

    Args:
        scheme: Scheme of the request as it reached the server, which behind a
            proxy is often `http` for a page that is open over https.
        headers: Headers of the request.
    """
    origin = headers.get("origin", "")
    if origin.startswith(("http://", "https://")):
        secure = origin.startswith("https://")
    else:
        proto = headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        secure = scheme in ("https", "wss") or proto == "https"
    return SECURE_BROWSER_ID_COOKIE if secure else BROWSER_ID_COOKIE


def new_browser_id(cookie_name: str) -> tuple[str, str]:
    """
    A new ID and the `Set-Cookie` header value that gives it to the browser.

    Args:
        cookie_name: The name from `browser_id_cookie_name()`.
    """
    browser_id = secrets.token_urlsafe(32)
    cookie = f"{cookie_name}={browser_id}; Path=/; HttpOnly; SameSite=Lax"
    if cookie_name == SECURE_BROWSER_ID_COOKIE:
        cookie += "; Secure"
    return browser_id, cookie
