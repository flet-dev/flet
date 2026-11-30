"""A web session is disconnected however its WebSocket connection ends."""

import asyncio
import contextlib
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
import pytest_asyncio
from fastapi import WebSocketDisconnect
from starlette.datastructures import URL

from flet_web.fastapi.flet_app import FletApp
from flet_web.fastapi.flet_app_manager import app_manager

pytestmark = pytest.mark.asyncio


def make_websocket(receive_bytes):
    """A stand-in for a FastAPI WebSocket whose `receive_bytes` is the given
    coroutine function and whose `send_bytes` fails like a closed socket."""
    websocket = MagicMock()
    websocket.client.host = "127.0.0.1"
    websocket.headers = {}
    websocket.cookies = {}
    websocket.url = URL("ws://localhost:8550/ws")
    websocket.scope = {}
    websocket.accept = AsyncMock()
    websocket.close = AsyncMock()
    websocket.receive_bytes = receive_bytes
    websocket.send_bytes = AsyncMock(
        side_effect=RuntimeError(
            "Cannot call 'send' once a close message has been sent."
        )
    )
    return websocket


@pytest_asyncio.fixture
async def app(monkeypatch):
    """A `FletApp` with `app_manager.disconnect_session` recorded instead of
    run."""
    disconnect_session = AsyncMock()
    monkeypatch.setattr(app_manager, "disconnect_session", disconnect_session)
    with ThreadPoolExecutor() as executor:
        app = FletApp(asyncio.get_running_loop(), executor, None, None)
        app.disconnect_session = disconnect_session
        yield app


def send_queue(app):
    return app._FletApp__send_queue


def attach_session(app):
    session = Mock()
    session.id = "session-1"
    app._FletApp__session = session
    return session


class TestSendFailure:
    """A failed send to a browser that is leaving."""

    async def test_session_is_disconnected(self, app):
        """When a send fails as the browser leaves, the session is still
        disconnected."""
        attach_session(app)

        async def receive_bytes():
            send_queue(app).put_nowait(b"\x00queued update")
            await asyncio.sleep(0.05)
            raise WebSocketDisconnect()

        websocket = make_websocket(receive_bytes)

        await asyncio.wait_for(app.handle(websocket), timeout=5)

        websocket.send_bytes.assert_awaited()
        app.disconnect_session.assert_awaited_once()
        assert "session-1" in app.disconnect_session.await_args.args[0]

    async def test_later_updates_are_dropped(self, app):
        """After a failed send, later updates are dropped, not left queued, and
        the socket is closed."""
        attach_session(app)
        receiving = asyncio.Event()
        leave = asyncio.Event()

        async def receive_bytes():
            receiving.set()
            await leave.wait()
            raise WebSocketDisconnect()

        websocket = make_websocket(receive_bytes)
        handle = asyncio.create_task(app.handle(websocket))
        await asyncio.wait_for(receiving.wait(), timeout=5)

        try:
            queue = send_queue(app)
            for i in range(100):
                queue.put_nowait(b"\x00update %d" % i)
            for _ in range(10):
                await asyncio.sleep(0)

            assert queue.qsize() == 0
            assert websocket.send_bytes.await_count == 1
            websocket.close.assert_awaited()
        finally:
            leave.set()
            with contextlib.suppress(Exception):
                await asyncio.wait_for(handle, timeout=5)
        app.disconnect_session.assert_awaited_once()


class TestNoSession:
    """A connection that ends before the client registers a session."""

    async def test_handle_returns(self, app):
        """A connection closed before the client registers ends without
        disconnecting a session."""

        async def receive_bytes():
            raise WebSocketDisconnect()

        websocket = make_websocket(receive_bytes)

        await asyncio.wait_for(app.handle(websocket), timeout=5)

        app.disconnect_session.assert_not_awaited()
