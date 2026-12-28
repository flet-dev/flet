import asyncio
import os
from typing import Optional

from fastapi import Request, WebSocket
from starlette.middleware.base import BaseHTTPMiddleware

from flet.app import AppCallable
from flet.controls.types import RouteUrlStrategy, WebRenderer
from flet_web.fastapi.flet_app import (
    DEFAULT_FLET_OAUTH_STATE_TIMEOUT,
    DEFAULT_FLET_SESSION_TIMEOUT,
    FletApp,
    app_manager,
)
from flet_web.fastapi.flet_fastapi import FastAPI
from flet_web.fastapi.flet_oauth import FletOAuth
from flet_web.fastapi.flet_static_files import FletStaticFiles
from flet_web.fastapi.flet_upload import FletUpload


def app(
    main: AppCallable,
    before_main: Optional[AppCallable] = None,
    proxy_path: Optional[str] = None,
    assets_dir: Optional[str] = None,
    app_name: Optional[str] = None,
    app_short_name: Optional[str] = None,
    app_description: Optional[str] = None,
    web_renderer: WebRenderer = WebRenderer.AUTO,
    route_url_strategy: RouteUrlStrategy = RouteUrlStrategy.PATH,
    no_cdn: bool = False,
    upload_dir: Optional[str] = None,
    upload_endpoint_path: Optional[str] = None,
    max_upload_size: Optional[int] = None,
    secret_key: Optional[str] = None,
    session_timeout_seconds: int = DEFAULT_FLET_SESSION_TIMEOUT,
    oauth_state_timeout_seconds: int = DEFAULT_FLET_OAUTH_STATE_TIMEOUT,
):
    """
    Mount all Flet FastAPI handlers in one call.

    Args:
        main: Application entry point. It is called for newly connected users.
            Handler (function or coroutine) must have 1 parameter of
            instance :class:`~flet.Page`.
        before_main: Called after `Page` was created, but before calling `main`.
        proxy_path: URL prefix when the app is mounted under a proxy.
        assets_dir: path to app's assets directory. A relative path is resolved
            against the current working directory.
        app_name: PWA application name.
        app_short_name: PWA application short name.
        app_description: PWA application description.
        web_renderer: web renderer defaulting to `WebRenderer.AUTO`.
        route_url_strategy: routing URL strategy: `path` (default) or `hash`.
        no_cdn: do not load resources from CDN.
        upload_dir: an absolute path to a directory with uploaded files.
        upload_endpoint_path: absolute URL of upload endpoint, e.g. `/upload`.
        max_upload_size: maximum size of a single upload, bytes. Unlimited if `None`.
        secret_key: secret key to sign and verify upload requests.
        session_timeout_seconds: session lifetime, in seconds,
            after the user disconnected.
        oauth_state_timeout_seconds: OAuth state lifetime, in seconds,
            which is the maximum allowed time between starting OAuth flow and
            redirecting to OAuth callback URL.
    """

    env_assets_dir = os.getenv("FLET_ASSETS_DIR")
    if env_assets_dir:
        assets_dir = env_assets_dir

    env_upload_dir = os.getenv("FLET_UPLOAD_DIR")
    if env_upload_dir:
        upload_dir = env_upload_dir

    env_websocket_endpoint = os.getenv("FLET_WEBSOCKET_HANDLER_ENDPOINT")
    websocket_endpoint = (
        "ws" if not env_websocket_endpoint else env_websocket_endpoint.strip("/")
    )

    env_upload_endpoint = os.getenv("FLET_UPLOAD_HANDLER_ENDPOINT")
    upload_endpoint = (
        "upload" if not env_upload_endpoint else env_upload_endpoint.strip("/")
    )

    env_oauth_callback_endpoint = os.getenv("FLET_OAUTH_CALLBACK_HANDLER_ENDPOINT")
    oauth_callback_endpoint = (
        "oauth_callback"
        if not env_oauth_callback_endpoint
        else env_oauth_callback_endpoint.strip("/")
    )

    # No interactive docs: their routes would be matched before the static files
    # mounted at "/" below, taking app routes like "/docs" away from the app.
    fastapi_app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    static_files = FletStaticFiles(
        proxy_path=proxy_path,
        assets_dir=assets_dir,
        app_name=app_name,
        app_short_name=app_short_name,
        app_description=app_description,
        web_renderer=web_renderer,
        route_url_strategy=route_url_strategy,
        websocket_endpoint_path=websocket_endpoint,
        no_cdn=no_cdn,
    )

    @fastapi_app.websocket(f"/{websocket_endpoint}")
    async def app_handler(websocket: WebSocket):
        """
        Handles Flet WebSocket session lifecycle for one client connection.

        The handler creates a new `FletApp`
        instance and delegates message send/receive processing to it.
        """
        await FletApp(
            loop=asyncio.get_running_loop(),
            executor=app_manager.executor,
            main=main,
            before_main=before_main,
            session_timeout_seconds=session_timeout_seconds,
            oauth_state_timeout_seconds=oauth_state_timeout_seconds,
            upload_endpoint_path=upload_endpoint_path,
            secret_key=secret_key,
            route_url_strategy=static_files.route_url_strategy,
            proxy_path=proxy_path,
        ).handle(websocket)

    if upload_dir:

        @fastapi_app.put(
            f"/{upload_endpoint_path if upload_endpoint_path else upload_endpoint}"
        )
        async def upload_handler(request: Request):
            """
            Handles signed file uploads routed through the Flet upload endpoint.
            """
            await FletUpload(
                upload_dir=upload_dir,
                max_upload_size=max_upload_size,
                secret_key=secret_key,
            ).handle(request)

    @fastapi_app.api_route(f"/{oauth_callback_endpoint}", methods=["GET", "POST"])
    async def oauth_redirect_handler(request: Request):
        """
        Handles OAuth provider callback redirect and returns auth response.
        """
        return await FletOAuth().handle(request)

    fastapi_app.mount(path="/", app=static_files)

    # Add middleware for custom headers
    class CustomHeadersMiddleware(BaseHTTPMiddleware):
        """
        Injects security/CORS headers required by browser-side Flet runtime.
        """

        async def dispatch(self, request: Request, call_next):
            """
            Adds fixed response headers for isolation and cross-origin access.

            Returns:
                The downstream response with added headers.
            """
            response = await call_next(request)
            response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
            response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
            response.headers["Access-Control-Allow-Origin"] = "*"
            return response

    fastapi_app.add_middleware(CustomHeadersMiddleware)

    return fastapi_app
