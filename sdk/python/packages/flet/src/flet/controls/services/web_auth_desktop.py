from __future__ import annotations

import asyncio
import contextlib
import inspect
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlparse

from flet.controls.services.web_auth_web import matches_callback_url

# Shared callback segment: path on http(s)/loopback, host on mobile custom schemes.
OAUTH_CALLBACK_PATH = "/oauth_callback"
DEFAULT_LOOPBACK_PORT = 8550

_LOOPBACK_COMPLETE_HTML = (
    "<!DOCTYPE html><html><head><meta charset='utf-8'>"
    "<title>Sign-in</title></head><body>"
    "<p>You can close this window and return to the app.</p>"
    "</body></html>"
)

# How long a single loopback connection may take to send its request line
# before it is dropped, so speculative/idle browser connections cannot
# stall completion (issue 7).
_REQUEST_READ_TIMEOUT_SECONDS = 5.0


class LoopbackCancelledError(RuntimeError):
    """Raised in a pending loopback wait when the capture is cancelled."""


@dataclass
class LoopbackCapture:
    """Python-owned loopback HTTP listener for desktop WebAuth."""

    host: str = "127.0.0.1"
    port: int = 0
    path: str = OAUTH_CALLBACK_PATH
    redirect_url: str = ""
    complete_html: str = _LOOPBACK_COMPLETE_HTML
    _server: asyncio.AbstractServer | None = field(default=None, repr=False)
    _result: asyncio.Future[str] = field(default=None, repr=False)  # type: ignore[assignment]
    _closed: bool = field(default=False, repr=False)
    _expect: dict[str, str] | None = field(default=None, repr=False)
    _writers: set[asyncio.StreamWriter] = field(default_factory=set, repr=False)

    @classmethod
    async def bind(
        cls,
        *,
        port: int | None = None,
        path: str = OAUTH_CALLBACK_PATH,
        complete_html: str | None = None,
    ) -> LoopbackCapture:
        capture = cls(port=0 if port is None else int(port), path=path)
        if complete_html:
            capture.complete_html = complete_html
        capture._result = asyncio.get_running_loop().create_future()
        capture._server = await asyncio.start_server(
            capture._handle_client,
            host=capture.host,
            port=capture.port,
        )
        sockets = capture._server.sockets or []
        if not sockets:
            await capture.close()
            raise RuntimeError("WebAuth loopback server failed to bind.")
        bound_port = sockets[0].getsockname()[1]
        capture.port = int(bound_port)
        capture.redirect_url = f"http://{capture.host}:{capture.port}{capture.path}"
        return capture

    async def _handle_client(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        self._writers.add(writer)
        try:
            try:
                request_line = await asyncio.wait_for(
                    reader.readline(), timeout=_REQUEST_READ_TIMEOUT_SECONDS
                )
            except (asyncio.TimeoutError, ConnectionError):
                return
            try:
                while True:
                    line = await asyncio.wait_for(
                        reader.readline(), timeout=_REQUEST_READ_TIMEOUT_SECONDS
                    )
                    if not line or line in {b"\r\n", b"\n"}:
                        break
            except (asyncio.TimeoutError, ConnectionError):
                pass

            callback_url: str | None = None
            try:
                line = request_line.decode("latin-1").strip()
                method, target, *_ = line.split(" ")
                if method.upper() == "GET":
                    parsed = urlparse(target)
                    if parsed.path == self.path:
                        candidate = (
                            f"http://{self.host}:{self.port}"
                            f"{parsed.path}"
                            + (f"?{parsed.query}" if parsed.query else "")
                            + (f"#{parsed.fragment}" if parsed.fragment else "")
                        )
                        if matches_callback_url(
                            candidate, self.redirect_url, self._expect
                        ):
                            callback_url = candidate
            except Exception:
                callback_url = None

            if callback_url:
                body = self.complete_html.encode("utf-8")
                status = b"200 OK"
            else:
                # Not our callback (or expect mismatch): plain 404, and the
                # listener keeps waiting for the real one.
                body = b"Not Found"
                status = b"404 Not Found"
            try:
                writer.write(
                    b"HTTP/1.1 "
                    + status
                    + b"\r\nContent-Type: text/html; charset=utf-8\r\n"
                    + f"Content-Length: {len(body)}\r\n".encode("ascii")
                    + b"Connection: close\r\n\r\n"
                    + body
                )
                await writer.drain()
            except (ConnectionError, RuntimeError):
                pass

            if callback_url and self._result and not self._result.done():
                self._result.set_result(callback_url)
        finally:
            self._writers.discard(writer)
            with contextlib.suppress(Exception):
                writer.close()

    async def wait(self, timeout: float) -> str:
        assert self._result is not None
        try:
            return await asyncio.wait_for(self._result, timeout=timeout)
        except asyncio.TimeoutError:
            raise RuntimeError(
                f"WebAuth timed out waiting for OAuth callback ({timeout}s)."
            ) from None
        finally:
            await self.close()

    async def cancel(self) -> None:
        if self._result and not self._result.done():
            self._result.set_exception(LoopbackCancelledError("WebAuth cancelled."))
            # Mark retrieved so an abandoned session does not log
            # "exception never retrieved"; a waiter still sees it.
            self._result.add_done_callback(
                lambda f: None if f.cancelled() else f.exception()
            )
        await self.close()

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        server = self._server
        self._server = None
        if server is not None:
            server.close()
        # Shut any still-open connections (e.g. idle speculative browser
        # sockets) instead of waiting for them: since Python 3.12
        # Server.wait_closed() waits for every connection to finish,
        # which is exactly the hang in issue 7.
        for writer in list(self._writers):
            with contextlib.suppress(Exception):
                writer.close()
        self._writers.clear()


async def open_loopback_url(url: str) -> None:
    """Open the loopback authorize URL via the client (`UrlLauncher`).

    The browser must open on the machine running the client, which is not
    necessarily the machine running Python — so this goes through the
    client, never through Python's own `webbrowser`.
    """
    from flet.controls.services.url_launcher import UrlLauncher

    await UrlLauncher().launch_url(url)


async def authenticate_loopback(
    *,
    url: str,
    loopback: LoopbackCapture,
    timeout: float,
    open_browser=open_loopback_url,
    expect: Mapping[str, str] | None = None,
) -> dict:
    try:
        loopback._expect = dict(expect) if expect else None
        opened = open_browser(url)
        if inspect.isawaitable(opened):
            await opened
        callback_url = await loopback.wait(timeout)
        return {"callback_url": callback_url}
    except LoopbackCancelledError:
        await loopback.close()
        return {"error": "cancelled", "error_description": "WebAuth cancelled."}
    except RuntimeError as ex:
        await loopback.close()
        message = str(ex)
        code = "timeout" if "timed out" in message else "authenticate_failed"
        return {"error": code, "error_description": message}
    except Exception as ex:
        await loopback.close()
        return {
            "error": "authenticate_failed",
            "error_description": str(ex),
        }
