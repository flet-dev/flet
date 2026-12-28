import dataclasses
from datetime import datetime
from typing import Optional

from flet_web.fastapi.browser_id import BROWSER_ID_COOKIE


@dataclasses.dataclass
class OAuthState:
    """
    Temporary OAuth flow state persisted between auth start and callback.

    Instances are stored by `FletAppManager`
    and keyed by the `flet_oauth_state` cookie value.
    """

    session_id: str
    """
    Related Flet session identifier.
    """

    expires_at: datetime
    """
    UTC expiration timestamp after which this state is discarded.
    """

    browser_id: str
    """
    ID of the browser that started the sign-in.
    """

    browser_id_cookie: str = BROWSER_ID_COOKIE
    """
    Name of the cookie the browser keeps the ID in.
    """

    own_page: bool = True
    """
    Whether the sign-in was started by the app's own page, or by a client that isn't
    a browser. One started by a page of another site is never completed.
    """

    confirm: bool = False
    """
    Whether the browser is asked before the sign-in completes, because it was
    started by a client that isn't a browser and can't share a cookie with one.
    """

    confirm_token: Optional[str] = None
    """
    One-time value in the page that asks: the answer to it brings it back.
    """

    confirm_code: Optional[str] = None
    """
    Authorization code the browser had when it was asked.
    """

    same_machine: bool = False
    """
    Whether the sign-in started, and returns, on the server's own machine.
    """

    complete_page_url: Optional[str] = None
    """
    URL to redirect/open after OAuth flow completion, if provided.
    """

    complete_page_html: Optional[str] = None
    """
    Optional completion HTML returned after OAuth callback handling.
    """

    code: Optional[str] = None
    """
    Authorization code returned by OAuth provider, if successful.
    """

    error: Optional[str] = None
    """
    OAuth error code returned by provider, if flow failed.
    """

    error_description: Optional[str] = None
    """
    Human-readable OAuth error description, when available.
    """
