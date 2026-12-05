from __future__ import annotations

import asyncio
import contextlib
import inspect
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlparse

from flet.controls.services.web_auth_web import matches_callback_url

OAUTH_CALLBACK_PATH = "/oauth_callback"
"""The callback segment: the path on http(s) and loopback, the host on mobile custom
schemes."""

_LOOPBACK_COMPLETE_HTML = (
    "<!DOCTYPE html><html><head><meta charset='utf-8'>"
    "<title>Sign-in</title></head><body>"
    "<p>You can close this window and return to the app.</p>"
    "</body></html>"
)
"""The neutral page the browser shows when the app doesn't say how the sign-in
went."""

_REQUEST_READ_TIMEOUT_SECONDS = 5.0
"""How long a loopback connection may take to send its request line before it is
dropped, so speculative or idle browser connections can't stall the sign-in."""

_FINISH_TIMEOUT_SECONDS = 30.0
"""How long the browser's callback request waits for `finish()` before it is
answered with the neutral page: long enough for a token exchange."""


def _page_response(html: str) -> bytes:
    """An HTTP response that shows `html` and closes the connection."""
    body = html.encode("utf-8")
    return (
        b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
        + f"Content-Length: {len(body)}\r\n".encode("ascii")
        + b"Cache-Control: no-store\r\nConnection: close\r\n\r\n"
        + body
    )


def _redirect_response(url: str) -> bytes:
    """An HTTP response that redirects the browser to `url`."""
    return (
        b"HTTP/1.1 302 Found\r\n"
        + f"Location: {url}\r\n".encode()
        + b"Content-Length: 0\r\nCache-Control: no-store\r\n"
        + b"Connection: close\r\n\r\n"
    )


def finish_response(*, html: str | None = None, url: str | None = None) -> bytes:
    """The answer to the browser's callback request: a page, or a redirect.

    Raises:
        ValueError: If both are given, or `url` isn't an absolute http(s)
            URL on one line.
    """
    if html is not None and url is not None:
        raise ValueError("Pass html or url to finish(), not both.")
    if url is not None:
        parsed = urlparse(url)
        if (
            parsed.scheme.lower() not in ("http", "https")
            or not parsed.netloc
            or any(c in url for c in "\r\n")
        ):
            raise ValueError("finish(url=...) takes an absolute http(s) URL.")
        return _redirect_response(url)
    return _page_response(_LOOPBACK_COMPLETE_HTML if html is None else html)


class LoopbackCancelledError(RuntimeError):
    """Raised in a pending loopback wait when the capture is cancelled."""


@dataclass
class LoopbackCapture:
    """Python-owned loopback HTTP listener for desktop WebAuth."""

    host: str = "127.0.0.1"
    port: int = 0
    path: str = OAUTH_CALLBACK_PATH
    redirect_url: str = ""
    _server: asyncio.AbstractServer | None = field(default=None, repr=False)
    _result: asyncio.Future[str] = field(default=None, repr=False)  # type: ignore[assignment]
    _closed: bool = field(default=False, repr=False)
    _expect: dict[str, str] | None = field(default=None, repr=False)
    _armed: asyncio.Event = field(default_factory=asyncio.Event, repr=False)
    """Set once `authenticate()` has installed `_expect`: a request that arrives
    earlier waits for it, so it is matched against that filter."""

    _writers: set[asyncio.StreamWriter] = field(default_factory=set, repr=False)
    _held: asyncio.StreamWriter | None = field(default=None, repr=False)
    """The browser's callback request, held open until `finish()` answers it."""

    _answer: asyncio.Future[bytes] | None = field(default=None, repr=False)

    @classmethod
    async def bind(
        cls,
        *,
        port: int | None = None,
        path: str = OAUTH_CALLBACK_PATH,
    ) -> LoopbackCapture:
        """Start a listener on `127.0.0.1` and return it, with its `redirect_url`.

        Args:
            port: The port to listen on; a free one when not given.
            path: The callback path the listener accepts.

        Raises:
            RuntimeError: If the listener fails to bind.
            OSError: If `port` is taken.
        """
        capture = cls(port=0 if port is None else int(port), path=path)
        loop = asyncio.get_running_loop()
        capture._result = loop.create_future()
        capture._answer = loop.create_future()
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
        """Serve one browser connection: hold this sign-in's callback until
        `finish()` answers it, answer a reload of it with the neutral page, and
        refuse other requests with a 404."""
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

            if not self._armed.is_set():
                with contextlib.suppress(asyncio.TimeoutError):
                    await asyncio.wait_for(
                        self._armed.wait(), _REQUEST_READ_TIMEOUT_SECONDS
                    )

            callback_url: str | None = None
            try:
                line = request_line.decode("latin-1").strip()
                method, target, *_ = line.split(" ")
                if method.upper() == "GET":
                    parsed = urlparse(target)
                    if self._armed.is_set() and parsed.path == self.path:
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

            if callback_url and self._result and not self._result.done():
                # This login's callback: hold the request, so the browser
                # shows how the sign-in went once the app knows (finish()).
                self._writers.discard(writer)
                self._held = writer
                self._result.set_result(callback_url)
                assert self._answer is not None
                try:
                    response = await asyncio.wait_for(
                        asyncio.shield(self._answer), _FINISH_TIMEOUT_SECONDS
                    )
                except asyncio.TimeoutError:
                    response = finish_response()
            elif callback_url:
                # The same callback again (a reload): the neutral page.
                response = finish_response()
            else:
                # Not our callback (or expect mismatch): plain 404, and the
                # listener keeps waiting for the real one.
                body = b"Not Found"
                response = (
                    b"HTTP/1.1 404 Not Found\r\nContent-Type: text/plain\r\n"
                    + f"Content-Length: {len(body)}\r\n".encode("ascii")
                    + b"Connection: close\r\n\r\n"
                    + body
                )
            try:
                writer.write(response)
                await writer.drain()
            except (ConnectionError, RuntimeError):
                pass
        finally:
            if self._held is writer:
                self._held = None
            self._writers.discard(writer)
            with contextlib.suppress(Exception):
                writer.close()

    async def wait(self, timeout: float) -> str:
        """Wait for the sign-in's callback and return its URL, then stop listening.

        Raises:
            RuntimeError: If no callback arrives within `timeout` seconds.
            LoopbackCancelledError: If the capture is cancelled.
        """
        assert self._result is not None
        try:
            return await asyncio.wait_for(self._result, timeout=timeout)
        except asyncio.TimeoutError:
            raise RuntimeError(
                f"WebAuth timed out waiting for OAuth callback ({timeout}s)."
            ) from None
        finally:
            await self.close()

    def finish(self, *, html: str | None = None, url: str | None = None) -> None:
        """Answer the browser's held callback request (see `finish_response`).

        Only the first answer counts; one given before the callback arrives
        is used when it does.
        """
        response = finish_response(html=html, url=url)
        if self._answer is not None and not self._answer.done():
            self._answer.set_result(response)

    async def cancel(self) -> None:
        """Fail the pending `wait()` and stop listening. A browser already back
        and waiting gets the neutral page now, not after the finish timeout."""
        if self._answer is not None and not self._answer.done():
            self._answer.set_result(finish_response())
        if self._result and not self._result.done():
            self._result.set_exception(LoopbackCancelledError("WebAuth cancelled."))
            # Mark retrieved so an abandoned session does not log
            # "exception never retrieved"; a waiter still sees it.
            self._result.add_done_callback(
                lambda f: None if f.cancelled() else f.exception()
            )
        await self.close()

    async def close(self) -> None:
        """Stop listening and close the open connections, except the held callback
        request, which waits for `finish()` or its own timeout."""
        if self._closed:
            return
        self._closed = True
        server = self._server
        self._server = None
        if server is not None:
            server.close()
        # Shut any still-open connections (e.g. idle speculative browser
        # sockets) instead of waiting for them: since Python 3.12
        # Server.wait_closed() waits for every connection to finish. The held
        # callback request isn't among them: it waits for finish(), or its own
        # timeout.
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
    """
    Open `url` in the browser and wait for its callback on `loopback`.

    Args:
        url: The authorization URL to open.
        loopback: The listener the callback comes back to.
        timeout: How many seconds to wait for the callback.
        open_browser: Opens `url`; may return an awaitable.
        expect: Query parameters the callback must carry, such as `state`.

    Returns:
        `{"callback_url": ...}`, or `{"error": ..., "error_description": ...}`
            with `cancelled`, `timeout` or `authenticate_failed` as the error.
    """
    try:
        loopback._expect = dict(expect) if expect else None
        loopback._armed.set()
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
