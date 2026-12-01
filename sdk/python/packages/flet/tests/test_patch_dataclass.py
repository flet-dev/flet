from dataclasses import dataclass, field

import msgpack

import flet as ft
from flet.controls.base_control import BaseControl, control
from flet.controls.base_page import PageMediaData
from flet.controls.object_patch import ObjectPatch
from flet.controls.padding import Padding
from flet.controls.page import Page
from flet.controls.types import Brightness, PagePlatform
from flet.messaging.connection import Connection
from flet.messaging.protocol import configure_encode_object_for_msgpack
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
