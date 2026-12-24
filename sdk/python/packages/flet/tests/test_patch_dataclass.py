from dataclasses import dataclass, field
from typing import Annotated, Optional

import msgpack
import pytest

import flet as ft
from flet.controls.base_control import BaseControl, control
from flet.controls.base_page import PageMediaData
from flet.controls.context import _context_page
from flet.controls.object_patch import ObjectPatch, Operation
from flet.controls.padding import Padding
from flet.controls.page import Page
from flet.controls.types import Brightness, PagePlatform
from flet.messaging.connection import Connection
from flet.messaging.protocol import MessageAction, configure_encode_object_for_msgpack
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub
from flet.utils import patch_dataclass


def test_simple_patch_dataclass():
    @dataclass
    class Config:
        retries: int
        timeout: float

    @dataclass
    class AppSettings:
        debug: bool
        config: Config

    settings = AppSettings(debug=False, config=Config(retries=3, timeout=1.0))

    patch = {"debug": True, "config": {"timeout": 2.5}}

    patch_dataclass(settings, patch)

    assert settings.debug
    assert isinstance(settings.config, Config)
    assert settings.config.timeout == 2.5


def test_patch_optional_dataclass_with_union_operator():
    @dataclass
    class Point:
        x: int
        y: int

    @dataclass
    class Marker:
        point: Point | None = None

    marker = Marker()
    patch_dataclass(marker, {"point": {"x": 1, "y": 2}})
    assert marker.point == Point(1, 2)

    patch_dataclass(marker, {"point": {"y": 3}})
    assert marker.point == Point(1, 3)

    patch_dataclass(marker, {"point": None})
    assert marker.point is None


def test_patch_existing_slotted_dataclass():
    @dataclass(slots=True)
    class Point:
        x: int
        y: int

    @dataclass
    class Marker:
        point: Point

    shared = Point(1, 2)
    marker = Marker(shared)
    patch_dataclass(marker, {"point": {"x": 3}})

    assert marker.point == Point(3, 2)
    assert shared == Point(1, 2)


def test_encode_emits_overridden_defaults():
    @control("BaseTestControl")
    class BaseTestControl(BaseControl):
        foo: int = 0

    @control("ChildTestControl")
    class ChildTestControl(BaseTestControl):
        foo: int = 5

    encoder = configure_encode_object_for_msgpack(BaseControl)
    encoded = encoder(ChildTestControl())

    assert encoded["foo"] == 5


def test_value_decorator_registers_value_marker():
    value = ft.Alignment(1, 2)

    assert isinstance(value, ft.Value)
    assert issubclass(type(value), ft.Value)


def test_encode_uses_value_fast_path():
    encoder = configure_encode_object_for_msgpack(BaseControl)
    value = ft.Alignment(1, 2)

    encoded = encoder(value)

    assert encoded == {"x": 1, "y": 2}
    assert hasattr(value, "__prev_classes")
    assert getattr(value, "__prev_classes") == {}
    assert hasattr(value, "__prev_lists")
    assert getattr(value, "__prev_lists") == {}
    assert hasattr(value, "__prev_dicts")
    assert getattr(value, "__prev_dicts") == {}


def test_encode_preserves_explicit_empty_value_lists_and_dicts():
    """Explicit empty list/dict values should reach Dart as intentional overrides."""

    @ft.value
    class TestConfiguration:
        items: list[int] | None = None
        options: dict[str, int] | None = None

    encoder = configure_encode_object_for_msgpack(BaseControl)
    encoded = encoder(TestConfiguration(items=[], options={}))

    assert encoded["items"] == []
    assert encoded["options"] == {}


def test_encode_keeps_default_structural_empty_lists_sparse():
    """Default structural empty lists should remain omitted from protocol payloads."""

    @ft.value
    class TestConfiguration:
        items: list[int] = field(default_factory=list)

    encoder = configure_encode_object_for_msgpack(BaseControl)
    encoded = encoder(TestConfiguration())

    assert "items" not in encoded


def test_encode_serializes_nested_controls_in_value_lists():
    """Nested controls in value lists should serialize with control metadata."""

    @ft.value
    class TestConfiguration:
        controls: list[ft.Control] | None = None

    value = TestConfiguration(controls=[ft.Text("A")])
    packed = msgpack.packb(
        value,
        default=configure_encode_object_for_msgpack(BaseControl),
        use_bin_type=True,
    )
    encoded = msgpack.unpackb(packed, raw=False)

    assert encoded["controls"][0]["_c"] == "Text"
    assert encoded["controls"][0]["value"] == "A"


def test_controls_inside_value_objects_keep_nearest_control_parent():
    """Controls nested in value objects should still belong to their host control."""

    @ft.value
    class TestConfiguration:
        controls: list[ft.Control] | None = None

    @control("HostControl")
    class HostControl(BaseControl):
        configuration: TestConfiguration | None = None

    nested = ft.IconButton(icon=ft.Icons.PLAY_ARROW, on_click=lambda _: None)
    host = HostControl(configuration=TestConfiguration(controls=[nested]))

    ObjectPatch.from_diff(None, host, control_cls=BaseControl)

    assert nested.parent is host

    host = HostControl()
    ObjectPatch.from_diff(None, host, control_cls=BaseControl)
    nested = ft.IconButton(icon=ft.Icons.PLAY_ARROW, on_click=lambda _: None)
    host.configuration = TestConfiguration(controls=[nested])

    ObjectPatch.from_diff(host, host, control_cls=BaseControl)

    assert nested.parent is host


def test_page_patch_dataclass():
    conn = Connection()
    conn.pubsubhub = PubSubHub()
    page = Page(sess=Session(conn))

    assert page.window.width is None
    assert page.window.height is None
    assert page.debug is False

    patch_dataclass(
        page,
        {
            "pwa": False,
            "web": False,
            "debug": True,
            "window": {
                "maximized": False,
                "minimized": False,
                "full_screen": False,
                "always_on_top": False,
                "focused": True,
                "visible": True,
                "width": 800.0,
                "height": 628.0,
                "top": 232.0,
                "left": -1360.0,
                "opacity": 1.0,
            },
            "platform_brightness": "light",
            "media": {
                "padding": {"top": 0.0, "right": 0.0, "bottom": 0.0, "left": 0.0},
                "view_padding": {"top": 0.0, "right": 0.0, "bottom": 0.0, "left": 0.0},
                "view_insets": {"top": 0.0, "right": 0.0, "bottom": 0.0, "left": 0.0},
            },
            "width": 800.0,
            "height": 600.0,
            "route": "/",
            "platform": "macos",
        },
    )

    # 1 -calculate diff
    patch, added_controls, removed_controls = ObjectPatch.from_diff(
        None, page, control_cls=BaseControl
    )

    # 2 - convert patch to hierarchy
    graph_patch = patch.to_message()
    print("Patch 1:", graph_patch)

    msg = msgpack.packb(
        graph_patch, default=configure_encode_object_for_msgpack(BaseControl)
    )

    print("Message 1:", msg)

    # print(page)
    assert page.window.width == 800.0
    assert page.window.height == 628.0
    assert page.debug is True
    # assert page._prev_debug is True
    assert page.platform_brightness == Brightness.LIGHT
    # assert page._prev_platform_brightness == Brightness.LIGHT
    print("page.media:", page.media)
    assert isinstance(page.media, PageMediaData)
    assert isinstance(page.media.padding, Padding)
    assert isinstance(page.media.view_insets, Padding)
    assert isinstance(page.media.view_padding, Padding)
    # assert page.media.padding._prev_left == 0.0
    # assert page.media.view_insets._prev_top == 0.0
    assert page.platform == PagePlatform.MACOS

    # 1 -calculate diff
    patch, _, _ = ObjectPatch.from_diff(page, page, control_cls=BaseControl)

    # 2 - convert patch to hierarchy
    graph_patch = patch.to_message()
    print("PATCH 1:", graph_patch)

    assert graph_patch == [[0]]

    page.media.padding.left = 1
    page.platform_brightness = Brightness.DARK
    page.window.width = 1024
    page.window.height = 768

    # 1 -calculate diff
    patch, _, _ = ObjectPatch.from_diff(page, page, control_cls=BaseControl)

    # 2 - convert patch to hierarchy
    graph_patch = patch.to_message()
    print("PATCH 2:", graph_patch)

    # TODO - fix tests
    # assert graph_patch["window"]["width"] == 1024
    # assert graph_patch["platform_brightness"] == Brightness.DARK
    # assert graph_patch["media"]["padding"]["left"] == 1

    msg = msgpack.packb(
        graph_patch, default=configure_encode_object_for_msgpack(BaseControl)
    )

    print("Message 2:", msg)


def test_dirty_tracks_changed_fields_and_clears_after_diff():
    @control("DirtyTrackControl")
    class DirtyTrackControl(BaseControl):
        value: int = 0

    c = DirtyTrackControl()

    # Configure dataclass tracking internals on initial add.
    ObjectPatch.from_diff(None, c, control_cls=BaseControl)

    c.value = 1
    c.value = 2

    assert "value" in c._dirty

    patch, _, _ = ObjectPatch.from_diff(c, c, control_cls=BaseControl)

    assert len(c._dirty) == 0
    assert any(
        op["op"] == "replace" and op["path"] == ["value"] and op["value"] == 2
        for op in patch.patch
    )


def test_prev_snapshots_are_released_when_changed_field_becomes_none():
    @control("ListTrackControl")
    class ListTrackControl(BaseControl):
        items: list[int] | None = None
        title: str = ""

    c = ListTrackControl(items=[1], title="a")

    # Configure dataclass tracking internals on initial add.
    ObjectPatch.from_diff(None, c, control_cls=BaseControl)

    # Seed __prev_lists with a tracked list snapshot as done by protocol encoding.
    setattr(c, "__prev_lists", {"items": [1, 2]})
    assert "items" in getattr(c, "__prev_lists")

    # Change list field to None and another field afterwards; __prev_lists must still
    # release "items" regardless of other changed field values.
    c.items = None
    c.title = "b"
    ObjectPatch.from_diff(c, c, control_cls=BaseControl)

    assert "items" not in getattr(c, "__prev_lists")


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


@control("TagPicker")
class _TagPicker(ft.Control):
    """A control whose `tags` list the client can change."""

    tags: Annotated[Optional[list[str]], ft.ClientPolicy.WRITABLE] = None


class TestUserInput:
    """Values a user enters in the client."""

    @pytest.mark.parametrize("in_place", [False, True])
    def test_unsent_selection_survives_client_input(self, session, in_place):
        """A pending selection wins until sent, then the user can change it."""
        button = ft.SegmentedButton(
            segments=[ft.Segment(value=v, label=v) for v in ("a", "b", "c")],
            selected={"a"},
            allow_multiple_selection=True,
        )
        _mount(session, button)
        if in_place:
            button.selected.add("b")
        else:
            button.selected = {"a", "b"}

        session.apply_patch(button._i, {"selected": ["c"]})

        assert button.selected == {"a", "b"}
        assert _sent_fields(session) == {"selected": ["a", "b"]}

        session.apply_patch(button._i, {"selected": ["c", "b"]})
        session.apply_patch(button._i, {"selected": ["a"]})
        assert button.selected == {"a"}
        assert _sent_fields(session) == {}

    def test_unsent_list_is_sent_against_the_client_list(self, session):
        """An unsent list replaces the list the client reported, not an older one."""
        picker = _TagPicker(tags=["red"])
        _mount(session, picker)
        picker.tags = ["red", "blue"]

        session.apply_patch(picker._i, {"tags": ["red", "green"]})
        assert picker.tags == ["red", "blue"]

        session.connection.messages.clear()
        session.patch_control(picker)
        ops = [
            op
            for message in session.connection.messages
            for op in message.body.patch[1:]
        ]
        client = ["red", "green"]
        for op, _, index, *value in ops:
            if op == Operation.Replace:
                client[index] = value[0]
            elif op == Operation.Add:
                client.insert(index, value[0])
            elif op == Operation.Remove:
                del client[index]
        assert client == ["red", "blue"]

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
