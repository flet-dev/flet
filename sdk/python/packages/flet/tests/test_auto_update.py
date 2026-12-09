"""Tests for auto-update at the end of event handlers."""

import asyncio
import gc
import importlib
from types import SimpleNamespace
from typing import Any, Optional
from unittest.mock import AsyncMock

import msgpack
import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.controls.context import (
    UpdateBehavior,
    _context_page,
    _update_behavior_context_var,
)
from flet.controls.object_patch import Operation
from flet.messaging.connection import Connection
from flet.messaging.protocol import (
    configure_encode_object_for_msgpack,
    decode_ext_from_msgpack,
)
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub

_on_session_created = importlib.import_module("flet.app").__get_on_session_created


def _wire(obj: Any) -> Any:
    """Round-trip `obj` through the msgpack encoding every real transport uses."""
    packed = msgpack.packb(
        obj, default=configure_encode_object_for_msgpack(BaseControl)
    )
    return msgpack.unpackb(
        packed, ext_hook=decode_ext_from_msgpack, strict_map_key=False
    )


class _WireConnection(Connection):
    """Records sent messages, encoded the way real transports do, and the changes
    their patches carry."""

    def __init__(self):
        """Start with no recorded messages."""
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.session: Optional[Session] = None
        self.messages: list[Any] = []
        self.changes: list[tuple[Any, Any, Any]] = []

    def send_message(self, message):
        """Encode and record `message`, and the changes in its patch."""
        body = _wire(message.body)
        self.messages.append(body)
        if self.session and isinstance(body, dict) and "patch" in body:
            self.changes.extend(_patch_changes(self.session, body))

    def clear(self):
        """Forget the recorded messages and changes."""
        self.messages.clear()
        self.changes.clear()


def _patch_changes(session: Session, body: dict) -> list[tuple[Any, Any, Any]]:
    """Returns `(object, key, value)` for each value the patch in `body` sets."""
    tree, *operations = body["patch"]
    nodes: dict[int, Any] = {}

    def walk(node: list, obj: Any):
        nodes[node[0]] = obj
        for key, child in (node[1] if len(node) > 1 else {}).items():
            walk(child, obj[key] if isinstance(key, int) else getattr(obj, key))

    walk(tree, session.index.get(body["id"]))
    return [
        (nodes.get(op[1]), op[2], op[3])
        for op in operations
        if op[0] in (Operation.Replace.value, Operation.Add.value)
    ]


@pytest.fixture(autouse=True)
def _fresh_update_behavior():
    """Start each test with its own auto-update state."""
    token = _update_behavior_context_var.set(UpdateBehavior())
    yield
    _update_behavior_context_var.reset(token)


@pytest.fixture
def session():
    """A session whose client has registered and received the page."""
    s = Session(_WireConnection())
    s.connection.session = s
    token = _context_page.set(s.page)
    yield s
    _context_page.reset(token)


def _register(session: Session, *controls: ft.Control):
    """Put `controls` on the page and send the page to the client."""
    session.page.controls = list(controls)
    _wire(session.get_page_patch())


def _sent(session: Session, control: ft.Control, key: str, value: Any) -> bool:
    """Whether a patch set `key` of `control` to `value`."""
    return any(
        obj is control and k == key and v == value
        for obj, k, v in session.connection.changes
    )


def _sent_control(session: Session, text: str) -> bool:
    """Whether a patch added a control that shows `text`."""
    return any(text in repr(v) for _, _, v in session.connection.changes)


async def _click(session: Session, handler) -> None:
    """Dispatch a click to a new button that runs `handler`."""
    button = ft.Button("Go", on_click=handler)
    session.page.controls.append(button)
    session.page.update()
    session.connection.clear()
    await session.dispatch_event(button._i, "click", None)


class TestPageMethods:
    """Flet's page methods leave a handler's auto-update on."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "act",
        [
            lambda page: page.show_dialog(ft.SnackBar(ft.Text("Saved"))),
            lambda page: page.pop_dialog(),
            lambda page: page.add(ft.Text("Added")),
            lambda page: page.insert(0, ft.Text("Inserted")),
            lambda page: page.remove(page.controls[-1]),
        ],
        ids=["show_dialog", "pop_dialog", "add", "insert", "remove"],
    )
    @pytest.mark.parametrize("change_first", [True, False], ids=["before", "after"])
    async def test_handler_changes_are_sent_next_to_page_methods(
        self, session, act, change_first
    ):
        """A handler's changes reach the client next to a page method that updates."""
        status = ft.Text("Working")
        _register(session, status)
        session.page.show_dialog(ft.AlertDialog(title=ft.Text("Open")))

        def handler(e):
            if change_first:
                status.value = "Failed"
            act(e.page)
            if not change_first:
                status.value = "Failed"

        await _click(session, handler)

        assert _sent(session, status, "value", "Failed")

    @pytest.mark.asyncio
    async def test_explicit_update_still_turns_auto_update_off(self, session):
        """A handler's own `.update()` keeps auto-update off across `show_dialog()`."""
        status = ft.Text("Working")
        other = ft.Text("Other")
        _register(session, status, other)

        def handler(e):
            other.value = "Updated"
            other.update()
            e.page.show_dialog(ft.SnackBar(ft.Text("Saved")))
            status.value = "Failed"

        await _click(session, handler)

        assert _sent(session, other, "value", "Updated")
        assert _sent_control(session, "Saved")
        assert not _sent(session, status, "value", "Failed")

    @pytest.mark.asyncio
    async def test_show_dialog_sends_the_dialog_with_auto_update_off(self, session):
        """`show_dialog()` sends the dialog when the handler turned auto-update off."""
        status = ft.Text("Working")
        _register(session, status)

        def handler(e):
            ft.context.disable_auto_update()
            e.page.show_dialog(ft.SnackBar(ft.Text("Saved")))
            status.value = "Failed"

        await _click(session, handler)

        assert _sent_control(session, "Saved")
        assert not _sent(session, status, "value", "Failed")

    @pytest.mark.asyncio
    async def test_update_in_did_mount_still_turns_auto_update_off(self, session):
        """An `.update()` in `did_mount()` during `page.add()` counts as explicit."""
        status = ft.Text("Working")
        _register(session, status)

        @ft.control
        class Mounted(ft.Text):
            def did_mount(self):
                self.value = "Mounted"
                self.update()

        def handler(e):
            e.page.add(Mounted("New"))
            status.value = "Failed"

        await _click(session, handler)

        assert _sent(session, session.page.controls[-1], "value", "Mounted")
        assert not _sent(session, status, "value", "Failed")


class TestNestedEvents:
    """An event that runs inside a handler leaves the handler's auto-update state."""

    @pytest.fixture
    def views(self, session, monkeypatch):
        """Two views, `/` and `/second`; `push_route()` doesn't wait for a client."""
        monkeypatch.setattr(ft.Page, "push_route", AsyncMock())
        status = ft.Text("Working")
        other = ft.Text("Other")
        session.page.views = [
            ft.View(route="/", controls=[status, other]),
            ft.View(route="/second"),
        ]
        _wire(session.get_page_patch())
        return status, other

    @pytest.mark.asyncio
    async def test_on_views_pop_until_leaves_the_callers_auto_update_on(
        self, session, views
    ):
        """`disable_auto_update()` in `on_views_pop_until` stays in that handler."""
        status, _ = views

        def on_views_pop_until(e):
            ft.context.disable_auto_update()

        async def handler(e):
            await e.page.pop_views_until("/")
            status.value = "Back"

        session.page.on_views_pop_until = on_views_pop_until
        await _click(session, handler)

        assert _sent(session, status, "value", "Back")

    @pytest.mark.asyncio
    async def test_on_views_pop_until_keeps_the_callers_explicit_update(
        self, session, views
    ):
        """A caller's `.update()` keeps auto-update off after `pop_views_until()`."""
        status, other = views

        async def handler(e):
            other.value = "Updated"
            other.update()
            await e.page.pop_views_until("/")
            status.value = "Failed"

        session.page.on_views_pop_until = lambda e: None
        await _click(session, handler)

        assert _sent(session, other, "value", "Updated")
        assert not _sent(session, status, "value", "Failed")


class TestScheduledUpdate:
    """A scheduled update doesn't count as the handler's `.update()`."""

    @pytest.mark.asyncio
    async def test_changes_after_a_scheduled_update_are_sent(self, session):
        """An async handler's changes after `schedule_update()` ran are sent."""
        status = ft.Text("Working")
        _register(session, status)

        async def handler(e):
            status.value = "Scheduled"
            e.page.schedule_update()
            await asyncio.sleep(0.01)
            status.value = "Done"

        await _click(session, handler)

        assert _sent(session, status, "value", "Scheduled")
        assert _sent(session, status, "value", "Done")
        session.close()


class TestRemovedAncestor:
    """Auto-update after a handler removes an ancestor of its control."""

    @pytest.mark.asyncio
    async def test_multi_view_is_updated_after_the_ancestor_is_collected(self, session):
        """Auto-update finds the MultiView when the removed ancestor is collected."""
        status = ft.Text("Working")
        button = ft.Button("Remove")
        column = ft.Column([ft.Container(button)])
        view = ft.MultiView(
            view_id=1, initial_data={}, views=[ft.View(controls=[status, column])]
        )
        session.page.multi_views.append(view)
        _register(session)

        def on_click(e):
            status.value = "Removed"
            column.controls.pop()
            column._internal_update()
            gc.collect()

        button.on_click = on_click
        session.connection.clear()

        await session.dispatch_event(button._i, "click", None)

        assert _sent(session, status, "value", "Removed")


class TestOnDismiss:
    """Auto-update after a dialog's `on_dismiss` handler."""

    @pytest.mark.asyncio
    async def test_dismiss_without_handler_only_removes_dialog(self, session):
        status = ft.Text("Original")
        _register(session, status)
        dialog = ft.SnackBar(ft.Text("Saved"))
        session.page.show_dialog(dialog)
        session.connection.clear()

        status.value = "Pending"
        await session.dispatch_event(dialog._i, "dismiss", None)

        assert dialog._i not in session.index
        assert [m["id"] for m in session.connection.messages] == [
            session.page._dialogs._i
        ]

    @pytest.mark.asyncio
    async def test_on_dismiss_changes_are_sent(self, session):
        """Changes made in a dialog's `on_dismiss` handler reach the client."""
        status = ft.Text("Open")
        _register(session, status)

        def on_dismiss(e):
            status.value = "Dismissed"

        dialog = ft.AlertDialog(title=ft.Text("Dialog"), on_dismiss=on_dismiss)
        session.page.show_dialog(dialog)
        session.connection.clear()

        await session.dispatch_event(dialog._i, "dismiss", None)

        assert dialog not in session.page._dialogs.controls
        assert _sent(session, status, "value", "Dismissed")

    @pytest.mark.asyncio
    async def test_on_dismiss_updates_the_multi_view_that_showed_the_dialog(
        self, session
    ):
        """Auto-update after a dismiss starts from the dialog's mounted ancestor."""
        status = ft.Text("Open")
        view = ft.MultiView(
            view_id=1, initial_data={}, views=[ft.View(controls=[status])]
        )
        session.page.multi_views.append(view)
        _register(session)

        def on_dismiss(e):
            status.value = "Dismissed"

        dialog = ft.AlertDialog(title=ft.Text("Dialog"), on_dismiss=on_dismiss)
        view.show_dialog(dialog)
        session.connection.clear()

        await session.dispatch_event(dialog._i, "dismiss", None)

        assert _sent(session, status, "value", "Dismissed")

    @pytest.mark.asyncio
    async def test_explicit_update_in_on_dismiss_turns_auto_update_off(self, session):
        """An `on_dismiss` handler's own `.update()` keeps auto-update off."""
        status = ft.Text("Open")
        other = ft.Text("Other")
        _register(session, status, other)

        def on_dismiss(e):
            other.value = "Updated"
            other.update()
            status.value = "Dismissed"

        dialog = ft.AlertDialog(title=ft.Text("Dialog"), on_dismiss=on_dismiss)
        session.page.show_dialog(dialog)
        session.connection.clear()

        await session.dispatch_event(dialog._i, "dismiss", None)

        assert _sent(session, other, "value", "Updated")
        assert not _sent(session, status, "value", "Dismissed")


class TestGeneratorMain:
    """Auto-update between the steps of a generator `main()`."""

    @pytest.mark.asyncio
    async def test_generator_main_sends_each_step_in_test_mode(self):
        """In test mode, a generator `main()` sends the changes of every step."""
        session = Session(_WireConnection())
        session.connection.session = session
        session.page.test = True
        _wire(session.get_page_patch())
        status = ft.Text("Step 1")

        def main(page):
            page.controls.append(status)
            yield
            status.value = "Step 2"
            yield
            status.value = "Step 3"

        await _on_session_created(main)(session)
        await asyncio.sleep(0)

        assert session.page._internals["test_ready"] is True
        assert _sent(session, status, "value", "Step 2")
        assert _sent(session, status, "value", "Step 3")
        session.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("automatic", ["Pending"]),
        ("explicit", ["Sent explicitly"]),
        ("disabled", []),
    ],
)
async def test_host_app_updates_before_initial_pump(
    session, monkeypatch, mode, expected
):
    """The first pump sees exactly the changes the host app's main() publishes."""
    testing = pytest.importorskip("flet.testing")
    status = ft.Text("Original")
    _register(session, status)

    def main(page):
        if mode == "explicit":
            status.value = "Sent explicitly"
            status.update()
        elif mode == "disabled":
            ft.context.disable_auto_update()
        status.value = "Pending"

    shutdown = asyncio.Event()

    async def run_server(entrypoint, **kwargs):
        await _on_session_created(entrypoint)(session)
        await shutdown.wait()

    values_at_pump = None

    async def pump(tester, **kwargs):
        nonlocal values_at_pump
        values_at_pump = [
            value
            for obj, key, value in session.connection.changes
            if obj is status and key == "value"
        ]

    for name in ("FLET_TEST_DEVICE_MODE", "FLET_TEST_APP_BINARY", "FLET_TEST_USE_HTTP"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(ft, "run_async", run_server)
    monkeypatch.setattr(testing.Tester, "pump_and_settle", pump)
    monkeypatch.setattr(
        asyncio,
        "create_subprocess_exec",
        AsyncMock(return_value=SimpleNamespace(stdout=None, returncode=None)),
    )
    app = testing.FletTestApp(".", flet_app_main=main, tcp_port=12345)
    try:
        await app.start()
    finally:
        shutdown.set()

    assert values_at_pump == expected
    assert _sent(session, status, "value", "Pending") == (mode == "automatic")
