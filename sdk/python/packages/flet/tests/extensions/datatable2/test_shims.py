"""flet-datatable2's deprecated classes send core DataTable controls."""

import warnings

import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.messaging.protocol import configure_encode_object_for_msgpack

from ...common import make_diff, make_msg

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

fdt = pytest.importorskip("flet_datatable2")

encode = configure_encode_object_for_msgpack(BaseControl)


def _sent(control):
    control._before_update_safe()
    return encode(control)


def _table(**kwargs):
    return fdt.DataTable2(
        columns=[fdt.DataColumn2("A"), ft.DataColumn("B")],
        rows=[fdt.DataRow2([ft.DataCell("1"), ft.DataCell("2")])],
        **kwargs,
    )


def test_shims_send_core_types():
    table = _table()
    assert _sent(table)["_c"] == "DataTable"
    assert _sent(table.columns[0])["_c"] == "DataColumn"
    assert _sent(table.rows[0])["_c"] == "DataRow"
    assert isinstance(table, ft.DataTable)
    assert isinstance(table.columns[0], ft.DataColumn)
    assert isinstance(table.rows[0], ft.DataRow)


def test_datatable2_scrolls_by_default():
    assert _sent(_table())["scroll"] == ft.ScrollMode.AUTO


def test_table_sends_legacy_properties_for_the_renderer():
    sent = _sent(_table(data_row_height=40, min_width=600, bottom_margin=8))
    assert sent["data_row_height"] == 40
    assert sent["min_width"] == 600
    assert sent["bottom_margin"] == 8
    assert "min_width" in sent["_internals"]["skip_properties"]


def test_datatable2_patches_scroll_bars_independently():
    table = _table(
        visible_horizontal_scroll_bar=False, visible_vertical_scroll_bar=True
    )
    sent = _sent(table)
    assert sent["scroll"] == ft.ScrollMode.AUTO
    assert sent["visible_horizontal_scroll_bar"] is False
    assert sent["visible_vertical_scroll_bar"] is True
    make_msg(table, {}, show_details=False)
    table.visible_vertical_scroll_bar = False
    patch, *_ = make_diff(table, show_details=False)
    assert patch == [
        {"op": "replace", "path": ["visible_vertical_scroll_bar"], "value": False}
    ]


@pytest.mark.parametrize(
    ("create", "name", "value"),
    [
        (_table, "data_row_height", 40),
        (_table, "min_width", 600),
        (_table, "bottom_margin", 8),
        (lambda **kw: fdt.DataColumn2("A", **kw), "fixed_width", 80),
        (
            lambda **kw: fdt.DataRow2([ft.DataCell("1")], **kw),
            "specific_row_height",
            30,
        ),
    ],
)
def test_clearing_old_property_patches_the_renderer(create, name, value):
    control = create(**{name: value})
    make_msg(control, {}, show_details=False)
    setattr(control, name, None)
    patch, *_ = make_diff(control, show_details=False)
    assert patch == [{"op": "replace", "path": [name], "value": None}]


def test_legacy_constructor_positions():
    columns = [fdt.DataColumn2("A", False, None, None, 80, ft.DataColumnSize.L)]
    assert columns[0].fixed_width == 80
    assert columns[0].size is ft.DataColumnSize.L
    assert fdt.DataTable2(600, columns=columns).min_width == 600
    assert fdt.DataTable2(None, columns, [], True).sort_ascending

    decoration = ft.BoxDecoration()

    def handler():
        pass

    row = fdt.DataRow2(
        [ft.DataCell("1")],
        None,
        False,
        None,
        None,
        decoration,
        30,
        None,
        None,
        None,
        handler,
    )
    row._before_update_safe()
    assert row.decoration is decoration
    assert row.specific_row_height == 30
    assert row.on_tap is handler


def test_datatable2_keeps_positional_arguments():
    columns = [fdt.DataColumn2("A")]
    table = fdt.DataTable2(columns, [])
    assert table.columns is columns
    assert table.min_width is None


def test_datatable2_keeps_core_properties():
    sent = _sent(_table(fixed_left_columns=1, sm_ratio=0.5, empty=ft.Text("None")))
    assert sent["fixed_left_columns"] == 1
    assert sent["sm_ratio"] == 0.5
    assert isinstance(sent["empty"], ft.Text)


def test_datacolumn2_maps_fixed_width_and_defaults_to_small():
    sent = _sent(fdt.DataColumn2("A", fixed_width=120))
    assert sent["fixed_width"] == 120
    assert sent["size"] == ft.DataColumnSize.S
    assert fdt.DataColumnSize is ft.DataColumnSize


def test_datarow2_maps_specific_row_height():
    sent = _sent(
        fdt.DataRow2([ft.DataCell("1")], specific_row_height=33, on_tap=lambda: None)
    )
    assert sent["specific_row_height"] == 33
    assert sent["on_tap"] is True


@pytest.mark.parametrize(
    "create",
    [
        lambda: fdt.DataTable2(columns=[ft.DataColumn("A")]),
        lambda: fdt.DataColumn2("A"),
        lambda: fdt.DataRow2([ft.DataCell("1")]),
    ],
)
def test_each_shim_warns_once_at_the_caller(create):
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always", DeprecationWarning)
        create()

    assert len(captured) == 1
    message = str(captured[0].message)
    assert "deprecated since version 1.2.0" in message
    assert "removed in version 1.5.0" in message
    assert captured[0].filename == __file__
