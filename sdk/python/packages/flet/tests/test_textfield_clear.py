"""Tests `TextField.clear()` and fields whose `value` isn't bound to state."""

import asyncio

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

FIELD_TYPES = [ft.TextField, ft.CupertinoTextField]


def _encode(value) -> bytes:
    """Encodes `value` like a transport does, which records the diff snapshots."""
    return msgpack.packb(
        value, default=configure_encode_object_for_msgpack(BaseControl)
    )


class _RecordingConnection(Connection):
    def __init__(self):
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.messages = []

    def send_message(self, message):
        _encode([message.action, message.body])
        self.messages.append(message)


@pytest.fixture
def session():
    session = Session(_RecordingConnection())
    token = _context_page.set(session.page)
    yield session
    _context_page.reset(token)


def _mount(session: Session, control: ft.Control):
    """Adds `control` to the page and sends the page to the client."""
    session.page.controls.append(control)
    _encode(session.get_page_patch())
    session.connection.messages.clear()


def _patches(session: Session) -> list:
    """Returns the bodies of the patches sent to the client, and forgets them."""
    messages = session.connection.messages
    bodies = [m.body for m in messages if m.action == MessageAction.PATCH_CONTROL]
    messages.clear()
    return bodies


def _assert_only_clear_sent(session: Session, field: ft.TextField):
    (body,) = _patches(session)
    assert body.id == field._i
    assert [op[2:] for op in body.patch[1:]] == [["value", ""]]


@pytest.mark.asyncio
@pytest.mark.parametrize("field_type", FIELD_TYPES)
@pytest.mark.parametrize("frozen", [False, True])
@pytest.mark.parametrize(
    "state", [{}, {"visible": False}, {"disabled": True}, {"read_only": True}]
)
async def test_clear_empties_the_field_in_any_state(session, field_type, frozen, state):
    """`clear()` works where the client can't edit the value, and on frozen fields."""
    field = field_type(value="hello", **state)
    _mount(session, field)
    if frozen:
        object.__setattr__(field, "_frozen", True)

    await field.clear()

    assert field.value == ""
    _assert_only_clear_sent(session, field)


@pytest.mark.asyncio
@pytest.mark.parametrize("field_type", FIELD_TYPES)
async def test_clear_replaces_a_pending_value(session, field_type):
    """The next update doesn't send the value set before `clear()`."""
    field = field_type()
    _mount(session, field)
    field.value = "pending"

    await field.clear()
    _assert_only_clear_sent(session, field)

    session.patch_control(session.page)
    assert _patches(session) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("field_type", FIELD_TYPES)
@pytest.mark.parametrize("nested", [True, False], ids=["nested", "root"])
async def test_uncontrolled_field_survives_re_renders(session, field_type, nested):
    """A field with `value=None` keeps its text across re-renders until cleared."""
    fields = []
    set_label = None

    @ft.component
    def Form():
        nonlocal set_label
        label, set_label = ft.use_state("first")
        field = field_type(label=label, value=None)
        fields.append(field)
        return ft.Row([field]) if nested else field

    async def re_render(label):
        count = len(fields)
        set_label(label)
        for _ in range(100):
            await asyncio.sleep(0.01)
            if len(fields) > count and _patches(session):
                return
        pytest.fail("the component's update wasn't sent")

    session.start_updates_scheduler()
    try:
        session.page.render(Form)
        await asyncio.sleep(0.01)
        _encode(session.get_page_patch())
        session.connection.messages.clear()
        assert fields[-1].value is None

        session.apply_patch(fields[-1]._i, {"value": "hello"})
        await re_render("second")
        assert fields[-1].value == "hello"
        assert hasattr(fields[-1], "_frozen")

        # Text typed after the re-render replaces the text the new field took over.
        session.apply_patch(fields[-1]._i, {"value": "hello!"})
        assert fields[-1].value == "hello!"

        # A replaced root field still has its parent, so a handler of an earlier
        # render can clear the field on screen.
        live = fields[-1]
        target = live if nested else fields[-2]
        await target.clear()
        assert target.value == live.value == ""
        _assert_only_clear_sent(session, live)

        await re_render("third")
        assert fields[-1].value == ""
        with pytest.raises(RuntimeError, match="its `value` cannot be changed"):
            fields[-1].value = "x"
    finally:
        session.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("added_by", ["first render", "re-render"])
async def test_typing_into_a_field_whose_value_a_render_set(session, added_by):
    """Text typed into a field that a render created and then set a value on
    replaces that value, whether the first render or a later one added it."""
    fields = []
    set_show = None

    @ft.component
    def Form():
        nonlocal set_show
        show, set_show = ft.use_state(added_by == "first render")
        if not show:
            return ft.Column([ft.Text("x")])
        field = ft.TextField(label="a")
        field.value = "initial"
        fields.append(field)
        return ft.Column([ft.Text("x"), field])

    session.start_updates_scheduler()
    try:
        session.page.render(Form)
        await asyncio.sleep(0.01)
        _encode(session.get_page_patch())
        session.connection.messages.clear()
        if added_by == "re-render":
            set_show(True)
            for _ in range(100):
                await asyncio.sleep(0.01)
                if fields and _patches(session):
                    break

        session.apply_patch(fields[-1]._i, {"value": "typed"})
        assert fields[-1].value == "typed"
    finally:
        session.close()
