"""Tests that a client's report doesn't undo a Python change that wasn't sent yet."""

import msgpack
import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.controls.context import _context_page
from flet.messaging.connection import Connection
from flet.messaging.protocol import (
    MessageAction,
    configure_encode_object_for_msgpack,
)
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub


def _encode(value) -> bytes:
    """Encodes `value` like a transport does, which records the diff snapshots."""
    return msgpack.packb(
        value, default=configure_encode_object_for_msgpack(BaseControl)
    )


class _RecordingConnection(Connection):
    """A connection that keeps the messages sent to the client."""

    def __init__(self):
        """Creates the connection with an empty message log."""
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.messages = []

    def send_message(self, message):
        """Encodes `message` like a transport does and records it."""
        _encode([message.action, message.body])
        self.messages.append(message)


@pytest.fixture
def session():
    """A session whose page was sent to its client, so controls are indexed."""
    session = Session(_RecordingConnection())
    token = _context_page.set(session.page)
    yield session
    _context_page.reset(token)


def _mount(session: Session, *controls):
    """Adds `controls` to the page and sends the page to the client."""
    session.page.controls.extend(controls)
    _encode(session.get_page_patch())
    session.connection.messages.clear()


def _sent_fields(session: Session) -> dict:
    """Updates the page and returns the fields it sends to the client."""
    conn = session.connection
    conn.messages.clear()
    session.patch_control(session.page)
    sent = {}
    for message in conn.messages:
        if message.action == MessageAction.PATCH_CONTROL:
            sent.update({op[2]: op[3] for op in message.body.patch[1:]})
    conn.messages.clear()
    return sent


class TestWindowState:
    """The window state the desktop client reports after each window event."""

    def test_report_keeps_an_unsent_maximize(self, session):
        """`maximized = True` set after `page.add()` survives the client's report."""
        _mount(session, ft.Text("hello"))
        window = session.page.window
        window.maximized = True

        session.apply_patch(
            window._i, {"maximized": False, "focused": True, "width": 800.0}
        )

        assert window.maximized is True
        assert window.focused is True
        assert window.width == 800.0
        assert _sent_fields(session) == {"maximized": True}

    def test_registration_keeps_an_unsent_maximize(self, session):
        """The window state sent when the client registers keeps an unsent value."""
        window = session.page.window
        window.maximized = True

        session.apply_page_patch({"window": {"maximized": False, "width": 800.0}})

        assert window.maximized is True
        assert window.width == 800.0

    def test_report_after_the_update_is_applied(self, session):
        """Once the value was sent, the client's later state replaces it."""
        _mount(session)
        window = session.page.window
        window.maximized = True
        assert _sent_fields(session) == {"maximized": True}

        session.apply_patch(window._i, {"maximized": False})

        assert window.maximized is False
        assert _sent_fields(session) == {}

    def test_report_of_a_field_python_did_not_change_is_applied(self, session):
        """A user's resize is applied while another window field is unsent."""
        _mount(session)
        window = session.page.window
        window.maximized = True

        session.apply_patch(window._i, {"width": 640.0, "height": 480.0})

        assert (window.width, window.height) == (640.0, 480.0)
        assert _sent_fields(session) == {"maximized": True}


class TestUserInput:
    """Values a user enters in the client."""

    def test_typed_value_is_applied(self, session):
        """Text typed by the user replaces a value Python already sent."""
        field = ft.TextField(value="a")
        _mount(session, field)

        session.apply_patch(field._i, {"value": "ab"})

        assert field.value == "ab"
        assert _sent_fields(session) == {}

    def test_unsent_python_value_is_kept(self, session):
        """A value Python set but didn't send yet is sent rather than replaced."""
        field = ft.TextField(value="a")
        _mount(session, field)
        field.value = "reset"

        session.apply_patch(field._i, {"value": "ab"})

        assert field.value == "reset"
        assert _sent_fields(session) == {"value": "reset"}

    @pytest.mark.asyncio
    async def test_clear_replaces_an_unsent_value(self, session):
        """`clear()` empties a field whose Python value wasn't sent yet."""
        field = ft.TextField(value="a")
        _mount(session, field)
        field.value = "pending"

        await field.clear()

        assert field.value == ""
