import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.messaging.protocol import configure_encode_object_for_msgpack

encode = configure_encode_object_for_msgpack(BaseControl)


def _table(**kwargs):
    return ft.DataTable(
        columns=[ft.DataColumn("A"), ft.DataColumn("B")],
        rows=[ft.DataRow([ft.DataCell("1"), ft.DataCell("2")])],
        **kwargs,
    )


def test_default_mode_sends_no_scrolling_properties():
    encoded = encode(_table())
    for name in (
        "scroll",
        "empty",
        "fixed_top_rows",
        "fixed_left_columns",
        "sm_ratio",
        "lm_ratio",
        "min_content_width",
        "bottom_padding",
        "show_heading_checkbox",
    ):
        assert name not in encoded


def test_scrolling_properties_are_sent():
    table = _table(
        scroll=ft.ScrollMode.ALWAYS,
        fixed_top_rows=2,
        fixed_left_columns=1,
        min_content_width=600,
        bottom_padding=8,
        sm_ratio=0.5,
        lm_ratio=2,
        show_heading_checkbox=False,
        sort_arrow_icon=ft.Icons.ARROW_DOWNWARD,
        sort_arrow_animation_duration=ft.Duration(milliseconds=300),
        heading_row_decoration=ft.BoxDecoration(bgcolor=ft.Colors.RED),
    )
    encoded = encode(table)
    assert encoded["scroll"] == ft.ScrollMode.ALWAYS
    assert encoded["fixed_top_rows"] == 2
    assert encoded["fixed_left_columns"] == 1
    assert encoded["min_content_width"] == 600
    assert encoded["bottom_padding"] == 8
    assert encoded["sm_ratio"] == 0.5
    assert encoded["lm_ratio"] == 2
    assert encoded["show_heading_checkbox"] is False
    assert "sort_arrow_icon" in encoded
    assert "sort_arrow_animation_duration" in encoded
    assert "heading_row_decoration" in encoded


def test_layout_min_width_is_separate_from_min_content_width():
    encoded = encode(_table(scroll=ft.ScrollMode.AUTO, min_width=300))
    assert encoded["min_width"] == 300
    assert "min_content_width" not in encoded


def test_column_width_and_size_are_sent():
    column = ft.DataColumn("A", width=120, size=ft.DataColumnSize.L)
    encoded = encode(column)
    assert encoded["width"] == 120
    assert encoded["size"] == ft.DataColumnSize.L
    assert ft.DataColumnSize.L.value == "l"


def test_row_height_decoration_and_tap_handlers_are_sent():
    row = ft.DataRow(
        [ft.DataCell("1")],
        height=40,
        decoration=ft.BoxDecoration(bgcolor=ft.Colors.BLUE),
        on_tap=lambda: None,
        on_double_tap=lambda: None,
        on_secondary_tap=lambda: None,
        on_secondary_tap_down=lambda e: None,
    )
    encoded = encode(row)
    assert encoded["height"] == 40
    assert "decoration" in encoded
    for name in (
        "on_tap",
        "on_double_tap",
        "on_secondary_tap",
        "on_secondary_tap_down",
    ):
        assert encoded[name] is True


def test_new_fields_keep_existing_positional_arguments():
    column = ft.DataColumn("A", True)
    assert column.numeric is True
    assert column.width is None
    row = ft.DataRow([ft.DataCell("1")], ft.Colors.RED, True)
    assert row.color == ft.Colors.RED
    assert row.selected is True
    assert row.height is None
    table = ft.DataTable([ft.DataColumn("A")], [])
    assert table.scroll is None


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"fixed_top_rows": -1}, "fixed_top_rows"),
        ({"fixed_left_columns": -1}, "fixed_left_columns"),
        ({"sm_ratio": 0}, "sm_ratio"),
        ({"lm_ratio": -1}, "lm_ratio"),
    ],
)
def test_table_validation(kwargs, message):
    table = _table(**kwargs)
    with pytest.raises(ValueError, match=message):
        table._before_update_safe()


def test_column_and_row_validation():
    column = ft.DataColumn("A", width=-1)
    with pytest.raises(ValueError, match="width"):
        column._before_update_safe()
    row = ft.DataRow([ft.DataCell("1")], height=-1)
    with pytest.raises(ValueError, match="height"):
        row._before_update_safe()


def test_empty_is_sent_as_a_control():
    table = ft.DataTable(columns=[ft.DataColumn("A")], empty=ft.Text("No data"))
    assert isinstance(encode(table)["empty"], ft.Text)
