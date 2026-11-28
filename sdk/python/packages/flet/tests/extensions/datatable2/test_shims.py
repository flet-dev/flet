"""flet-datatable2's deprecated classes send core DataTable controls."""

import warnings

import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.messaging.protocol import configure_encode_object_for_msgpack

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


def test_datatable2_maps_renamed_properties():
    sent = _sent(_table(data_row_height=40, min_width=600, bottom_margin=8))
    assert sent["data_row_min_height"] == 40
    assert sent["data_row_max_height"] == 40
    assert sent["min_content_width"] == 600
    assert sent["bottom_padding"] == 8
    for name in ("data_row_height", "min_width", "bottom_margin"):
        assert name not in sent


@pytest.mark.parametrize(
    ("horizontal", "vertical", "scroll"),
    [
        (None, None, ft.ScrollMode.AUTO),
        (True, None, ft.ScrollMode.ALWAYS),
        (None, True, ft.ScrollMode.ALWAYS),
        (False, False, ft.ScrollMode.AUTO),
    ],
)
def test_datatable2_maps_scroll_bar_visibility(horizontal, vertical, scroll):
    sent = _sent(
        _table(
            visible_horizontal_scroll_bar=horizontal,
            visible_vertical_scroll_bar=vertical,
        )
    )
    assert sent["scroll"] == scroll
    assert "visible_horizontal_scroll_bar" not in sent
    assert "visible_vertical_scroll_bar" not in sent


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
    assert sent["width"] == 120
    assert sent["size"] == ft.DataColumnSize.S
    assert "fixed_width" not in sent
    assert fdt.DataColumnSize is ft.DataColumnSize


def test_datarow2_maps_specific_row_height():
    sent = _sent(
        fdt.DataRow2([ft.DataCell("1")], specific_row_height=33, on_tap=lambda: None)
    )
    assert sent["height"] == 33
    assert sent["on_tap"] is True
    assert "specific_row_height" not in sent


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
