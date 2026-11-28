"""A send that fails as the browser leaves still disconnects the session."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import msgpack
import pytest
from starlette.datastructures import URL
from starlette.websockets import WebSocketDisconnect

from flet.messaging.protocol import MessageAction
from flet_web.fastapi.flet_app import FletApp
from flet_web.fastapi.flet_app_manager import app_manager


class FakeWebSocket:
    """Registers once, then never receives again; every send fails."""

    def __init__(self):
        self.client = SimpleNamespace(host="127.0.0.1")
        self.headers = {"user-agent": "test"}
        self.cookies = {}
        self.url = URL("ws://localhost/ws")
        self.scope = {}
        self.sent = 0
        self.__registered = False

    async def accept(self):
        pass

    async def receive_bytes(self):
        if not self.__registered:
            self.__registered = True
            body = {"session_id": None, "page_name": "", "page": {}}
            return b"\x00" + msgpack.packb([MessageAction.REGISTER_CLIENT.value, body])
        await asyncio.Event().wait()  # the browser stops sending

    async def send_bytes(self, data):
        self.sent += 1
        raise WebSocketDisconnect(code=1006)


@pytest.mark.asyncio
async def test_failed_send_disconnects_session(monkeypatch):
    disconnected = []

    async def disconnect_session(session_id, session_timeout_seconds):
        disconnected.append((session_id, session_timeout_seconds))

    monkeypatch.setattr(app_manager, "disconnect_session", disconnect_session)

    async def main(page):
        pass

    websocket = FakeWebSocket()
    with ThreadPoolExecutor() as executor:
        app = FletApp(
            asyncio.get_running_loop(),
            executor,
            main,
            None,
            session_timeout_seconds=30,
        )
        await asyncio.wait_for(app.handle(websocket), timeout=5)

    assert websocket.sent == 1
    assert len(disconnected) == 1
    session_id, timeout = disconnected[0]
    assert timeout == 30
    assert await app_manager.get_session(session_id) is not None
    await app_manager.delete_session(session_id)
