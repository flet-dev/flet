"""Tests for auto-update at the end of event handlers."""

import asyncio
import importlib
from typing import Any

import msgpack
import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.controls.context import (
    UpdateBehavior,
    _context_page,
    _update_behavior_context_var,
)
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
    """Records the bodies of sent messages, encoded the way real transports do."""

    def __init__(self):
        """Start with no recorded messages."""
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.messages: list[Any] = []

    def send_message(self, message):
        """Encode and record `message`."""
        self.messages.append(_wire(message.body))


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
    token = _context_page.set(s.page)
    yield s
    _context_page.reset(token)


def _register(session: Session, *controls: ft.Control):
    """Put `controls` on the page and send the page to the client."""
    session.page.controls = list(controls)
    _wire(session.get_page_patch())


def _sent(session: Session, text: str) -> bool:
    """Whether `text` reached the client since the page was registered."""
    return text in repr(session.connection.messages)


async def _click(session: Session, handler) -> None:
    """Dispatch a click to a new button that runs `handler`."""
    button = ft.Button("Go", on_click=handler)
    session.page.controls.append(button)
    session.page.update()
    session.connection.messages.clear()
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

        assert _sent(session, "Failed")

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

        assert _sent(session, "Updated")
        assert _sent(session, "Saved")
        assert not _sent(session, "Failed")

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

        assert _sent(session, "Saved")
        assert not _sent(session, "Failed")


class TestOnDismiss:
    """Auto-update after a dialog's `on_dismiss` handler."""

    @pytest.mark.asyncio
    async def test_on_dismiss_changes_are_sent(self, session):
        """Changes made in a dialog's `on_dismiss` handler reach the client."""
        status = ft.Text("Open")
        _register(session, status)

        def on_dismiss(e):
            status.value = "Dismissed"

        dialog = ft.AlertDialog(title=ft.Text("Dialog"), on_dismiss=on_dismiss)
        session.page.show_dialog(dialog)
        session.connection.messages.clear()

        await session.dispatch_event(dialog._i, "dismiss", None)

        assert dialog not in session.page._dialogs.controls
        assert _sent(session, "Dismissed")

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
        session.connection.messages.clear()

        await session.dispatch_event(dialog._i, "dismiss", None)

        assert _sent(session, "Dismissed")


class TestGeneratorMain:
    """Auto-update between the steps of a generator `main()`."""

    @pytest.mark.asyncio
    async def test_generator_main_sends_each_step_in_test_mode(self):
        """In test mode, a generator `main()` sends the changes of every step."""
        session = Session(_WireConnection())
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
        assert _sent(session, "Step 2")
        assert _sent(session, "Step 3")
        session.close()
