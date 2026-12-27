import logging
import secrets

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

import flet_web.fastapi as flet_fastapi
from flet_web.fastapi.flet_app import BROWSER_ID_COOKIE
from flet_web.fastapi.flet_app_manager import app_manager

logger = logging.getLogger(flet_fastapi.__name__)

_DEFAULT_COMPLETE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Signed in successfully</title>
</head>
<body>
    <script type="text/javascript">
        window.close();
    </script>
    <p>You've been successfully signed in! You can close this tab or window now.</p>
</body>
</html>
"""
"""The page the browser shows after the server-callback sign-in, unless the app
gives its own."""

_CONFIRM_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Finish signing in?</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font: 16px/1.5 system-ui, sans-serif; max-width: 28rem;
            margin: 15vh auto; padding: 0 1rem; }
        button { font: inherit; padding: .5rem 1.25rem; }
    </style>
</head>
<body>
    <h1>Finish signing in?</h1>
    <p>This signs in an app outside this browser. Continue only if you've just
    chosen to sign in there.</p>
    <p>If someone sent you a link that led here, close this page: continuing would
    give them access to your account.</p>
    <form method="post"><button type="submit">Continue</button></form>
</body>
</html>
"""
"""The page that asks before signing in a desktop app whose Python runs on another
machine: it opens the system browser, which can't show that it started the sign-in."""

_CONFIRM_HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "frame-ancestors 'none'",
    "Referrer-Policy": "no-referrer",
}


class FletOAuth:
    """
    HTTP handler for OAuth callback.
    """

    def __init__(self) -> None:
        pass

    async def handle(self, request: Request):
        """
        Handle OAuth callback request.

        Request must contain minimum `code` and `state` query parameters.

        Only the browser that started the sign-in completes it.

        Returns either redirect to a Flet page or a HTML page with further instructions.
        """
        state_id = request.query_params.get("state")

        if not state_id:
            raise HTTPException(status_code=400, detail="Invalid state")

        state = app_manager.retrieve_state(state_id)

        if not state:
            raise HTTPException(status_code=400, detail="Invalid state")

        if state.confirm:
            if request.method != "POST":
                app_manager.store_state(state_id, state)
                return HTMLResponse(_CONFIRM_HTML, headers=_CONFIRM_HEADERS)
        elif not state.same_machine and not secrets.compare_digest(
            request.cookies.get(BROWSER_ID_COOKIE, "").encode(),
            state.browser_id.encode(),
        ):
            logger.warning(
                "Refused an OAuth callback from a browser that didn't start the "
                "sign-in. The app must be opened on the same host as the "
                "provider's redirect_url (%s).",
                request.url.hostname,
            )
            raise HTTPException(
                status_code=400,
                detail="This sign-in was started in another browser, or at another "
                "address of the app. Go back to the app and sign in again.",
            )

        session = await app_manager.get_session(state.session_id)
        if not session:
            raise HTTPException(status_code=500, detail="Session not found")

        state.code = request.query_params.get("code")
        state.error = request.query_params.get("error")
        state.error_description = request.query_params.get("error_description")

        if state.complete_page_url:
            app_manager.store_state(state_id, state)
            response = RedirectResponse(state.complete_page_url)
            response.set_cookie(
                "flet_oauth_state",
                state_id,
                max_age=300,
                httponly=True,
                secure=False,
                samesite="strict",
            )
            return response

        # Legacy server-side path: complete authorize in-session, then show
        # custom or default close-window HTML. WebAuth uses the static
        # web_auth_callback.html page instead and does not hit this handler.
        await session.page._authorize_callback(
            {
                "state": state_id,
                "code": state.code,
                "error": state.error,
                "error_description": state.error_description,
            }
        )
        html_content = state.complete_page_html or _DEFAULT_COMPLETE_HTML
        return HTMLResponse(content=html_content, status_code=200)
