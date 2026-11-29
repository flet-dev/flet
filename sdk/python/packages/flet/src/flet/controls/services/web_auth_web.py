from typing import Optional
from urllib.parse import urlparse, urlunparse

from flet.controls.services.web_auth_desktop import OAUTH_CALLBACK_PATH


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
    path = f"{base_path}{OAUTH_CALLBACK_PATH}" if base_path else OAUTH_CALLBACK_PATH
    return urlunparse((scheme, parsed.netloc, path, "", "", ""))
