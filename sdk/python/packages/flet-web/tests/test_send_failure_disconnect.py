"""A failed send disconnects the session even if the client sends nothing more."""

import asyncio
from concurrent.futures import ThreadPoolExecutor

import msgpack
import pytest
from starlette.websockets import WebSocket, WebSocketDisconnect

from flet_web.fastapi.flet_app import FletApp
from flet_web.fastapi.flet_app_manager import app_manager


@pytest.mark.asyncio
async def test_failed_send_disconnects_session_while_receive_is_blocked(
    monkeypatch,
):
    disconnected = []
    original = app_manager.disconnect_session

    async def spy(session_id, timeout):
        disconnected.append(session_id)
        await original(session_id, timeout)

    monkeypatch.setattr(app_manager, "disconnect_session", spy)

    loop = asyncio.get_running_loop()
    incoming = asyncio.Queue()
    register = msgpack.packb([1, {"session_id": "", "page_name": "", "page": {}}])
    incoming.put_nowait({"type": "websocket.connect"})
    incoming.put_nowait({"type": "websocket.receive", "bytes": b"\x00" + register})

    async def receive():
        # After registering, the client vanishes without a close frame, so
        # no further message ever arrives.
        return await incoming.get()

    async def send(message):
        if message["type"] == "websocket.send":
            raise OSError("client is gone")

    scope = {
        "type": "websocket",
        "path": "/ws",
        "headers": [],
        "query_string": b"",
        "scheme": "ws",
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 1234),
        "root_path": "",
        "subprotocols": [],
    }

    async def main(page):
        await asyncio.sleep(3600)

    with ThreadPoolExecutor() as executor:
        app = FletApp(loop, executor, main, None, session_timeout_seconds=60)
        with pytest.raises(WebSocketDisconnect):
            await asyncio.wait_for(
                app.handle(WebSocket(scope, receive, send)), timeout=2
            )

    assert len(disconnected) == 1
