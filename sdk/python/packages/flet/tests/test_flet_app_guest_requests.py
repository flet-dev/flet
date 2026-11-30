"""An embedded app asks its host with `page.request_host()`; the host answers in
`FletApp.on_guest_request`."""

import asyncio

import msgpack
import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.controls.context import _context_page
from flet.messaging.connection import Connection
from flet.messaging.protocol import MessageAction, configure_encode_object_for_msgpack
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub


def _pack(value):
    return msgpack.packb(
        value, default=configure_encode_object_for_msgpack(BaseControl)
    )


class _Connection(Connection):
    def __init__(self):
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.replies = []
        self.calls = []

    def send_message(self, message):
        _pack([message.action, message.body])
        if message.action == MessageAction.INVOKE_METHOD:
            call = message.body
            self.calls.append(call)
            if call.name == "reply_guest_request":
                self.replies.append((call.name, call.args))
                self.session.handle_invoke_method_results(
                    call.control_id, call.call_id, None, None
                )


_sessions = []  # parents are weak references: keep each test's session alive


async def _host(app: ft.FletApp) -> list:
    """Shows `app` on a host page; returns the list its replies go to."""
    session = Session(_Connection())
    session.connection.session = session
    _sessions.append(session)
    session.connection.loop = asyncio.get_running_loop()
    session.page.controls.append(app)
    _pack(session.get_page_patch())
    return session.connection.replies


async def _ask(app, replies, request="share", args=None, request_id=7):
    await app.page.session.dispatch_event(
        app._i,
        "guest_request",
        {"request_id": request_id, "request": request, "args": args},
    )
    for _ in range(100):
        if replies:
            break
        await asyncio.sleep(0.01)
    assert len(replies) == 1
    name, arguments = replies.pop()
    assert name == "reply_guest_request"
    assert arguments["request_id"] == request_id
    return {k: v for k, v in arguments.items() if k != "request_id"}


@pytest.mark.asyncio
async def test_handler_result_is_the_reply():
    seen = []

    async def on_request(e: ft.FletAppGuestRequestEvent):
        seen.append((e.request, e.args, e.control))
        await asyncio.sleep(0)
        return {"shared": True}

    app = ft.FletApp(url="", on_guest_request=on_request)
    replies = await _host(app)
    assert await _ask(app, replies, args={"title": "Notes"}) == {
        "result": {"shared": True}
    }
    assert seen == [("share", {"title": "Notes"}, app)]


@pytest.mark.asyncio
async def test_sync_handler_and_none_result():
    app = ft.FletApp(url="", on_guest_request=lambda e: None)
    replies = await _host(app)
    assert await _ask(app, replies) == {"result": None}


@pytest.mark.asyncio
async def test_unhandled_refused_and_failed():
    def on_request(e: ft.FletAppGuestRequestEvent):
        if e.request == "share":
            return ft.HostRequest.UNHANDLED
        if e.request == "ask":
            raise ft.HostRequestRefused("The user said no.")
        raise ValueError("boom")

    app = ft.FletApp(url="", on_guest_request=on_request)
    replies = await _host(app)
    assert (await _ask(app, replies, "share"))["error"]["kind"] == "unhandled"
    assert await _ask(app, replies, "ask") == {
        "error": {"kind": "refused", "message": "The user said no."}
    }
    assert await _ask(app, replies, "other") == {
        "error": {"kind": "failed", "message": "boom"}
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("result", [object(), {"callback": lambda: None}, 2**80])
async def test_unsendable_result_fails_the_request(result):
    app = ft.FletApp(url="", on_guest_request=lambda e: result)
    replies = await _host(app)
    assert (await _ask(app, replies))["error"]["kind"] == "failed"


@pytest.mark.asyncio
async def test_slow_handler_does_not_hold_up_other_events():
    release = asyncio.Event()
    titles = []

    async def on_request(e):
        await release.wait()
        return "done"

    app = ft.FletApp(
        url="",
        on_guest_request=on_request,
        on_title_change=lambda e: titles.append(e.data),
    )
    replies = await _host(app)
    session = app.page.session
    await session.dispatch_event(
        app._i, "guest_request", {"request_id": 1, "request": "slow", "args": None}
    )
    # The request is still waiting, yet the next event is handled.
    await session.dispatch_event(app._i, "title_change", "Hi")
    assert titles == ["Hi"]
    assert replies == []
    release.set()
    for _ in range(100):
        if replies:
            break
        await asyncio.sleep(0.01)
    assert replies == [("reply_guest_request", {"request_id": 1, "result": "done"})]


@pytest.mark.asyncio
async def test_request_host_returns_result_and_raises_errors(monkeypatch):
    calls = []
    answers = [
        {"result": {"fb_code": "c"}},
        {"error": {"kind": "refused", "message": "No"}},
    ]

    async def invoke(self, control_id, method_name, args, timeout, *, connection_bound):
        assert connection_bound
        calls.append((method_name, args, timeout))
        return answers.pop(0)

    monkeypatch.setattr(Session, "invoke_method", invoke)
    session = Session(_Connection())
    page = session.page
    page.embedded = True

    assert await page.request_host("fletbase.oauth", {"provider": "x"}, 30) == {
        "fb_code": "c"
    }
    assert calls == [
        (
            "request_host",
            {"name": "fletbase.oauth", "args": {"provider": "x"}, "timeout_ms": 30000},
            35,
        )
    ]
    with pytest.raises(ft.HostRequestError) as info:
        await page.request_host("fletbase.oauth")
    assert (info.value.kind, info.value.message) == ("refused", "No")
    assert calls[1][1]["timeout_ms"] is None and calls[1][2] is None


@pytest.mark.asyncio
async def test_request_host_outside_an_embedded_app():
    session = Session(_Connection())
    page = session.page
    with pytest.raises(ft.HostRequestError) as info:
        await page.request_host("share")
    assert info.value.kind == "not_embedded"


@pytest.mark.asyncio
async def test_cancelled_handler_replies_to_the_guest():
    cancelled = asyncio.get_running_loop().create_future()
    cancelled.cancel()

    async def answer(e):
        if e.request == "cancel":
            await cancelled
        return "ok"

    app = ft.FletApp(on_guest_request=answer)
    replies = await _host(app)
    assert (await _ask(app, replies, "cancel"))["error"]["kind"] == "failed"
    assert await _ask(app, replies) == {"result": "ok"}


@pytest.mark.asyncio
@pytest.mark.parametrize("reconnect", [False, True])
async def test_disconnect_while_handler_is_running_drops_reply(reconnect):
    started = asyncio.Event()
    release = asyncio.Event()

    async def answer():
        started.set()
        await release.wait()
        return "late"

    app = ft.FletApp(on_guest_request=answer)
    replies = await _host(app)
    session = app.page.session
    event = ft.FletAppGuestRequestEvent(
        control=app, name="guest_request", request="x", request_id=3
    )
    task = asyncio.create_task(
        app._answer_guest_request(event, session, session.connection)
    )
    await asyncio.wait_for(started.wait(), 1)
    await session.disconnect(session_timeout_seconds=3600)
    if reconnect:
        new_connection = _Connection()
        new_connection.session = session
        session.attach_connection(new_connection)
    release.set()
    await asyncio.wait_for(task, 1)
    assert replies == []
    if reconnect:
        assert new_connection.replies == []


@pytest.mark.asyncio
async def test_disconnect_while_waiting_for_reply_ack_ends_send(monkeypatch):
    app = ft.FletApp()
    replies = await _host(app)
    session = app.page.session
    # The host sent its reply, but the client disconnects before acknowledging it.
    monkeypatch.setattr(session, "handle_invoke_method_results", lambda *args: None)
    task = asyncio.create_task(app._send_guest_reply(3, {"result": "ok"}))
    await asyncio.sleep(0)
    assert len(replies) == 1
    assert not task.done()
    await session.disconnect(session_timeout_seconds=3600)
    await asyncio.wait_for(task, 1)


@pytest.mark.asyncio
async def test_guest_handler_limit_is_per_control_and_releases_capacity():
    started = []
    full = asyncio.Event()
    release = asyncio.Event()

    async def answer(e):
        started.append(e.request_id)
        if len(started) == 16:
            full.set()
        await release.wait()
        return "ok"

    app = ft.FletApp(on_guest_request=answer)
    replies = await _host(app)
    session = app.page.session
    sibling = ft.FletApp(on_guest_request=lambda: "sibling")
    session.page.add(sibling)
    running = [
        asyncio.create_task(
            app._answer_guest_request(
                ft.FletAppGuestRequestEvent(
                    control=app, name="guest_request", request="slow", request_id=i
                ),
                session,
                session.connection,
            )
        )
        for i in range(16)
    ]
    try:
        await asyncio.wait_for(full.wait(), 1)
        assert (await _ask(app, replies, request_id=16))["error"]["kind"] == "failed"
        assert len(started) == 16
        assert await _ask(sibling, replies, request_id=17) == {"result": "sibling"}
    finally:
        release.set()
        await asyncio.wait_for(asyncio.gather(*running), 1)
    assert len(replies) == 16
    replies.clear()
    assert await _ask(app, replies, request_id=18) == {"result": "ok"}


@pytest.mark.asyncio
async def test_before_event_can_decline_guest_request(monkeypatch):
    handled = []
    intercepted = []

    def intercept(self, event):
        intercepted.append((event.control, event.request))
        return False

    app = ft.FletApp(on_guest_request=lambda e: handled.append(e))
    monkeypatch.setattr(ft.FletApp, "before_event", intercept)
    replies = await _host(app)
    assert (await _ask(app, replies))["error"]["kind"] == "unhandled"
    assert intercepted == [(app, "share")]
    assert handled == []


@pytest.mark.asyncio
async def test_guest_request_replies_after_component_rerender(monkeypatch):
    monkeypatch.setattr("flet.controls.core.flet_app._MAX_GUEST_REQUESTS", 1)
    connection = _Connection()
    connection.loop = asyncio.get_running_loop()
    session = Session(connection)
    connection.session = session
    token = _context_page.set(session.page)
    rendered = asyncio.Event()
    release = asyncio.Event()

    @ft.component
    def Host():
        count, set_count = ft.use_state(0)

        async def answer():
            set_count(1)
            await release.wait()
            return "done"

        if count:
            rendered.set()
        return ft.Column([ft.Text(str(count)), ft.FletApp(on_guest_request=answer)])

    try:
        session.page.render(Host)
        _pack(session.get_page_patch())
        app = next(c for c in session.index.values() if isinstance(c, ft.FletApp))
        await session.dispatch_event(
            app._i, "guest_request", {"request_id": 3, "request": "share"}
        )
        await asyncio.wait_for(rendered.wait(), 1)
        current = session.index[app._i]
        assert current is not app
        assert (await _ask(current, connection.replies, request_id=4))["error"][
            "kind"
        ] == "failed"
        release.set()
        for _ in range(10):
            await asyncio.sleep(0)
        assert connection.replies == [
            ("reply_guest_request", {"request_id": 3, "result": "done"})
        ]
    finally:
        release.set()
        session.close()
        _context_page.reset(token)


@pytest.mark.asyncio
@pytest.mark.parametrize("close_session", [False, True])
async def test_guest_request_ends_when_transport_goes_away(close_session):
    connection = _Connection()
    session = Session(connection)
    page = session.page
    page.embedded = True
    request = asyncio.create_task(page.request_host("share"))
    await asyncio.sleep(0)
    (call,) = connection.calls
    if close_session:
        session.close()
    else:
        await session.disconnect(session_timeout_seconds=3600)

    with pytest.raises(ft.HostRequestError, match="disconnected") as info:
        await asyncio.wait_for(request, 1)
    assert info.value.kind == "unhandled"
    # Both a late result and a request started after disconnect are safe.
    session.handle_invoke_method_results(page._i, call.call_id, "late", None)
    with pytest.raises(ft.HostRequestError) as info:
        await asyncio.wait_for(page.request_host("share"), 1)
    assert info.value.kind == "unhandled"


@pytest.mark.asyncio
async def test_guest_request_translates_client_fallback_timeout(monkeypatch):
    session = Session(_Connection())
    page = session.page
    page.embedded = True
    loop = asyncio.get_running_loop()
    call_later = loop.call_later

    def expire_immediately(delay, callback, *args, **kwargs):
        assert delay == 6
        return call_later(0, callback, *args, **kwargs)

    monkeypatch.setattr(loop, "call_later", expire_immediately)
    with pytest.raises(ft.HostRequestError) as info:
        await page.request_host("share", timeout=1)
    assert info.value.kind == "timeout"
    assert isinstance(info.value.__cause__, TimeoutError)
