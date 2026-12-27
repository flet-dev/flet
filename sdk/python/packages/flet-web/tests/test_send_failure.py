"""WebSocket teardown detaches the session in the application context."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import msgpack
import pytest
from starlette.datastructures import URL
from starlette.websockets import WebSocketDisconnect

from flet.messaging.protocol import MessageAction
from flet_web.fastapi.flet_app import FletApp
from flet_web.fastapi.flet_app_manager import app_manager


class FakeWebSocket:
    """Register once, then close cleanly or fail while sending the response."""

    def __init__(self, fail_send):
        self.client = SimpleNamespace(host="127.0.0.1")
        self.headers = {"user-agent": "test"}
        self.cookies = {}
        self.url = URL("ws://localhost/ws")
        self.scope = {}
        self.fail_send = fail_send
        self.response_sent = asyncio.Event()
        self.__registered = False

    async def accept(self, headers=None):
        pass

    async def receive_bytes(self):
        if not self.__registered:
            self.__registered = True
            body = {"session_id": None, "page_name": "", "page": {}}
            return b"\x00" + msgpack.packb([MessageAction.REGISTER_CLIENT.value, body])
        await self.response_sent.wait()
        raise WebSocketDisconnect(code=1000)

    async def send_bytes(self, data):
        if self.fail_send:
            raise WebSocketDisconnect(code=1006)
        self.response_sent.set()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fail_send", [False, True], ids=["clean-close", "send-failure"]
)
async def test_disconnect_preserves_context_and_sets_expiry(fail_send, monkeypatch):
    monkeypatch.delenv("FLET_SESSION_TIMEOUT", raising=False)
    app_context = ContextVar("app_context", default=None)
    observed = []
    session = None

    async def on_disconnect(e):
        await asyncio.sleep(0)
        observed.append(app_context.get())

    def before_main(page):
        nonlocal session
        session = page.session
        app_context.set(session.id)
        page.on_disconnect = on_disconnect

    async def main(page):
        pass

    with ThreadPoolExecutor() as executor:
        app = FletApp(
            asyncio.get_running_loop(),
            executor,
            main,
            before_main,
            session_timeout_seconds=30,
        )
        timeout = timedelta(seconds=30)
        earliest_expiry = datetime.now(timezone.utc) + timeout
        try:
            await asyncio.wait_for(app.handle(FakeWebSocket(fail_send)), timeout=5)
            assert session is not None
            assert observed == [session.id]
            assert session.connection is None
            assert (
                earliest_expiry
                <= session.expires_at
                <= datetime.now(timezone.utc) + timeout
            )
        finally:
            if session is not None:
                await app_manager.delete_session(
                    app._FletApp__get_unique_session_id(session.id)
                )
