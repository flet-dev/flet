from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

from flet.utils.browser import open_in_browser

# Shared callback segment: path on http(s)/loopback, host on mobile custom schemes.
OAUTH_CALLBACK_PATH = "/oauth_callback"
DEFAULT_LOOPBACK_PORT = 8550

_LOOPBACK_COMPLETE_HTML = (
    "<!DOCTYPE html><html><head><meta charset='utf-8'>"
    "<title>Signed in</title></head><body>"
    "<p>You can close this window and return to the app.</p>"
    "</body></html>"
)


@dataclass
class LoopbackCapture:
    """Python-owned loopback HTTP listener for desktop WebAuth."""

    host: str = "127.0.0.1"
    port: int = 0
    path: str = OAUTH_CALLBACK_PATH
    redirect_url: str = ""
    _server: Optional[asyncio.AbstractServer] = field(default=None, repr=False)
    _result: asyncio.Future[str] = field(default=None, repr=False)  # type: ignore[assignment]
    _closed: bool = field(default=False, repr=False)

    @classmethod
    async def bind(
        cls,
        *,
        port: Optional[int] = None,
        path: str = OAUTH_CALLBACK_PATH,
    ) -> "LoopbackCapture":
        capture = cls(port=0 if port is None else int(port), path=path)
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
        try:
            request_line = await reader.readline()
            while True:
                line = await reader.readline()
                if not line or line in {b"\r\n", b"\n"}:
                    break

            callback_url: Optional[str] = None
            try:
                line = request_line.decode("latin-1").strip()
                method, target, *_ = line.split(" ")
                if method.upper() == "GET":
                    parsed = urlparse(target)
                    if parsed.path == self.path:
                        callback_url = (
                            f"http://{self.host}:{self.port}"
                            f"{parsed.path}"
                            + (f"?{parsed.query}" if parsed.query else "")
                            + (f"#{parsed.fragment}" if parsed.fragment else "")
                        )
            except Exception:
                callback_url = None

            body = _LOOPBACK_COMPLETE_HTML.encode("utf-8")
            status = b"200 OK" if callback_url else b"404 Not Found"
            if not callback_url:
                body = b"Not Found"
            writer.write(
                b"HTTP/1.1 "
                + status
                + b"\r\nContent-Type: text/html; charset=utf-8\r\n"
                + f"Content-Length: {len(body)}\r\n".encode("ascii")
                + b"Connection: close\r\n\r\n"
                + body
            )
            await writer.drain()

            if callback_url and self._result and not self._result.done():
                self._result.set_result(callback_url)
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass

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
            self._result.set_exception(RuntimeError("WebAuth cancelled."))
        await self.close()

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        server = self._server
        self._server = None
        if server is not None:
            server.close()
            try:
                await server.wait_closed()
            except Exception:
                pass


async def authenticate_loopback(
    *,
    url: str,
    loopback: LoopbackCapture,
    timeout: float,
    open_browser=open_in_browser,
) -> dict:
    try:
        open_browser(url)
        callback_url = await loopback.wait(timeout)
        return {"callback_url": callback_url}
    except Exception as ex:
        await loopback.close()
        return {
            "error": "authenticate_failed",
            "error_description": str(ex),
        }
