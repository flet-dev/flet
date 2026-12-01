from typing import Optional
from urllib.parse import urlparse, urlunparse

# Static BroadcastChannel page (no server OAuth state). Served from the web
# client assets for both FastAPI-hosted and flet build web apps.
WEB_AUTH_CALLBACK_PATH = "/web_auth_callback.html"


def derive_web_redirect_url(page_url: Optional[str], page_base_path: str = "/") -> str:
    if not page_url:
        raise ValueError(
            "page.url is required for WebAuth on web (app must be served over HTTP)."
        )
    parsed = urlparse(page_url)
    scheme = {"ws": "http", "wss": "https"}.get(
        parsed.scheme.lower(), parsed.scheme.lower()
    )
    if scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Cannot derive OAuth callback URL from page.url={page_url!r}.")
    base_path = (page_base_path or "/").rstrip("/")
    path = (
        f"{base_path}{WEB_AUTH_CALLBACK_PATH}"
        if base_path
        else WEB_AUTH_CALLBACK_PATH
    )
    return urlunparse((scheme, parsed.netloc, path, "", "", ""))
