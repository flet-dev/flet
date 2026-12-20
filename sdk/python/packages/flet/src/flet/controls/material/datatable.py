from dataclasses import dataclass, field
from enum import Enum
from typing import Annotated, Optional

from flet.controls.alignment import Alignment
from flet.controls.base_control import control
from flet.controls.border import Border, BorderSide
from flet.controls.border_radius import BorderRadiusValue
from flet.controls.box import BoxDecoration
from flet.controls.control import Control
from flet.controls.control_event import (
    ControlEventHandler,
    Event,
    EventHandler,
)
from flet.controls.control_state import ControlStateValue
from flet.controls.duration import DurationValue
from flet.controls.events import TapEvent
from flet.controls.gradients import Gradient
from flet.controls.icon_data import IconData
from flet.controls.layout_control import LayoutControl
from flet.controls.text_style import TextStyle
from flet.controls.theme import CheckboxTheme
from flet.controls.types import (
    ClipBehavior,
    ColorValue,
    MainAxisAlignment,
    Number,
    ScrollMode,
    StrOrControl,
)
from flet.utils.validation import V

__all__ = [
    "DataCell",
    "DataColumn",
    "DataColumnSize",
    "DataColumnSortEvent",
    "DataRow",
    "DataTable",
]


class DataColumnSize(Enum):
    """
    The share of the table width a column gets in a scrolling
    :class:`~flet.DataTable`.

    The table splits its width between its columns by their sizes, keeping the
    ratios between `S`, `M` and `L` columns: see
    :attr:`flet.DataTable.sm_ratio` and :attr:`flet.DataTable.lm_ratio`.
    """

    S = "s"
    """
    A small column: :attr:`flet.DataTable.sm_ratio` times as wide as a medium one.
    """

    M = "m"
    """
    A medium column.
    """

    L = "l"
    """
    A large column: :attr:`flet.DataTable.lm_ratio` times as wide as a medium one.
    """


@dataclass
class DataColumnSortEvent(Event["DataColumn"]):
    """
    Event emitted when a :class:`~flet.DataColumn` requests sorting.

    This event is delivered to :attr:`flet.DataColumn.on_sort` when the user triggers
    sorting from a column header. Use :attr:`column_index` and
    :attr:`ascending` to update table state (for example, `sort_column_index` and
    `sort_ascending` on :class:`~flet.DataTable`).
    """

    column_index: int = field(metadata={"data_field": "ci"})
    """
    Index of the column that requested sorting.
    """

    ascending: bool = field(metadata={"data_field": "asc"})
    """
    Requested sort direction: `True` for ascending, `False` for descending.
    """


@control("DataColumn")
class DataColumn(Control):
    """
    Column configuration for a :class:`~flet.DataTable`.
    """

    label: Annotated[
        StrOrControl,
        V.str_or_visible_control(),
    ]
    """
    The column heading.

    Typically, this will be a :class:`~flet.Text` control.
    It could also be an :class:`~flet.Icon` (typically using size 18),
    or a combination of both in a :class:`~flet.Row`.

    Raises:
        ValueError: If it is neither a string nor a visible `Control`.
    """

    numeric: bool = False
    """
    Whether this column represents numeric data or not.

    The contents of cells of columns containing numeric data are right-aligned.
    """

    tooltip: Optional[str] = field(default=None, kw_only=True)
    """
    The column heading's tooltip.

    This is a longer description of the column heading, for cases where the heading
    might have been abbreviated to keep the column width to a reasonable size.
    """

    heading_row_alignment: Optional[MainAxisAlignment] = None
    """
    Defines the horizontal layout of the label and sort indicator in the heading row.
    """

    on_sort: Optional[EventHandler[DataColumnSortEvent]] = None
    """
    Called when the user asks to sort the table using this column.

    If not set, the column will not be considered sortable.
    """

    width: Annotated[Optional[Number], V.ge(0)] = None
    """
    The fixed width of this column, in virtual pixels, including its cell padding.

    If not set, a table in the default mode sizes the column to its widest cell, and
    a scrolling table (with :attr:`flet.DataTable.scroll` set) gives the
    column a share of its width by :attr:`size`.

    Raises:
        ValueError: If it is negative.
    """

    size: Optional[DataColumnSize] = None
    """
    The share of the table width this column gets, relative to other columns.

    Ignored when :attr:`width` is set. Defaults to
    :attr:`flet.DataColumnSize.S`.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    def init(self):
        super().init()
        self._internals["skip_properties"] = ["tooltip"]


@control("DataCell")
class DataCell(Control):
    """
    The data for a cell of a :class:`~flet.DataTable`.
    """

    content: Annotated[
        StrOrControl,
        V.str_or_visible_control(),
    ]
    """
    The content of this cell.

    Typically a :class:`~flet.Text` control or a :class:`~flet.Dropdown` control.

    If the cell has no data, then a :class:`~flet.Text` control with placeholder text
    should be provided instead, and :attr:`placeholder` should be set to
    `True`.

    Tip:
        To lay out multiple children, set the :attr:`content` to a
        container-like control such as :class:`~flet.Row`, :class:`~flet.Column`, or
        :class:`~flet.Stack`, which have a `controls` property.

    Raises:
        ValueError: If it is neither a string nor a visible `Control`.
    """

    placeholder: bool = False
    """
    Whether the :attr:`content` is actually a placeholder.

    If this is `True`, the default text style for the cell is changed to be appropriate
    for placeholder text.
    """

    show_edit_icon: bool = False
    """
    Whether to show an edit icon at the end of this cell.

    This does not make the cell actually editable; the caller must implement editing
    behavior if desired (initiated from the :attr:`on_tap` callback).

    Note:
        If this is set, :attr:`on_tap` should also be set,
        otherwise tapping the icon will have no effect.
    """

    on_tap: Optional[ControlEventHandler["DataCell"]] = None
    """
    Called if this cell is tapped.

    Note:
        If this is `None` (including :attr:`on_double_tap`, :attr:`on_long_press`,
        :attr:`on_tap_cancel`, :attr:`on_tap_down`), tapping this cell will
        attempt to select its row (if :attr:`flet.DataRow.on_select_change` is \
        provided).
    """

    on_double_tap: Optional[ControlEventHandler["DataCell"]] = None
    """
    Called when this cell is double tapped.

    Note:
        If this is `None` (including :attr:`on_tap`, :attr:`on_long_press`,
        :attr:`on_tap_cancel`, :attr:`on_tap_down`), tapping this cell will
        attempt to select its row (if :attr:`flet.DataRow.on_select_change` is \
        provided).
    """

    on_long_press: Optional[ControlEventHandler["DataCell"]] = None
    """
    Called if this cell is long-pressed.

    Note:
        If this is `None` (including :attr:`on_tap`, :attr:`on_double_tap`,
        :attr:`on_tap_cancel`, :attr:`on_tap_down`), tapping this cell will attempt
        to select its row (if :attr:`flet.DataRow.on_select_change` is provided).
    """

    on_tap_cancel: Optional[ControlEventHandler["DataCell"]] = None
    """
    Called if the user cancels a tap was started on cell.

    Note:
        If this is `None` (including :attr:`on_tap`, :attr:`on_double_tap`,
        :attr:`on_long_press`, :attr:`on_tap_down`), tapping this cell will
        attempt to select its row (if :attr:`flet.DataRow.on_select_change` is \
        provided).
    """

    on_tap_down: Optional[EventHandler[TapEvent["DataCell"]]] = None
    """
    Called if this cell is tapped down.

    Note:
        If this is `None` (including :attr:`on_tap`, :attr:`on_double_tap`,
        :attr:`on_long_press`, :attr:`on_tap_cancel`), tapping this cell will
        attempt to select its row (if :attr:`flet.DataRow.on_select_change` is \
        provided).
    """


@control("DataRow")
class DataRow(Control):
    """
    Row configuration and cell data for a :class:`~flet.DataTable`.

    One row configuration must be provided for each row to display in the table.

    The data for this row of the table is provided in the :attr:`cells` property.
    """

    cells: Annotated[
        list[DataCell],
        V.visible_controls(min_count=1),
    ] = field(default_factory=list)
    """
    The data for this row: a list of :class:`~flet.DataCell` controls.

    Note:
        There must be exactly as many cells as there are visible
        :attr:`flet.DataTable.columns` in the table.

    Raises:
        ValueError: If it does not contain at least one visible :class:`~flet.DataCell`.
    """

    color: Optional[ControlStateValue[ColorValue]] = None
    """
    The color of this row.

    By default, the color is transparent unless selected. Selected rows has a grey
    translucent color.

    The effective color can depend on the :class:`~flet.ControlState`
    state, if the row is selected, pressed, hovered, focused, disabled or enabled. The
    color is painted as an overlay to the row. To make sure that the row's InkWell is
    visible (when pressed, hovered and focused), it is recommended to use a translucent
    color.
    """

    selected: bool = False
    """
    Whether the row is selected.

    If `on_select_change` is non-null for any row in the table, then a checkbox is
    shown at the start of each row. If the row is selected (`True`), the checkbox will
    be checked and the row will be highlighted.

    Otherwise, the checkbox, if present, will not be checked.
    """

    on_long_press: Optional[ControlEventHandler["DataRow"]] = None
    """
    Called when this row is long-pressed.

    If a :class:`~flet.DataCell` in the row has its :attr:`flet.DataCell.on_tap`,
    :attr:`flet.DataCell.on_double_tap`, :attr:`flet.DataCell.on_long_press`,
    :attr:`flet.DataCell.on_tap_cancel` or :attr:`flet.DataCell.on_tap_down`
    callback defined, that callback behavior overrides the gesture behavior of the row
    for that particular cell.
    """

    on_select_change: Optional[ControlEventHandler["DataRow"]] = None
    """
    Called when the user selects or unselects a selectable row.

    If this is not null, then this row is selectable. The current selection state of
    this row is given by selected.

    If any row is selectable, then the table's heading row will have a checkbox that
    can be checked to select all selectable rows (and which is checked if all the rows
    are selected), and each subsequent row will have a checkbox to toggle just that row.

    A row whose `on_select_change` callback is null is ignored for the purposes of
    determining the state of the "all" checkbox, and its checkbox is disabled.

    If a :class:`~flet.DataCell` in the row has its :attr:`flet.DataCell.on_tap`
    callback defined, that callback behavior overrides the gesture behavior of the
    row for that particular cell.
    """

    height: Annotated[Optional[Number], V.ge(0)] = None
    """
    The height of this row, in virtual pixels.

    If not set, the row is :attr:`flet.DataTable.data_row_min_height` high.

    Raises:
        ValueError: If it is negative.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    decoration: Optional[BoxDecoration] = None
    """
    The decoration painted behind this row.

    If set, :attr:`flet.DataTable.divider_thickness` has no effect on this row.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    on_tap: Optional[ControlEventHandler["DataRow"]] = None
    """
    Called when the row is tapped.

    Not called for a tap on a cell with a tap handler of its own
    (:attr:`~flet.DataCell.on_tap`, :attr:`~flet.DataCell.on_double_tap`,
    :attr:`~flet.DataCell.on_long_press`, :attr:`~flet.DataCell.on_tap_cancel`
    or :attr:`~flet.DataCell.on_tap_down`).

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    on_double_tap: Optional[ControlEventHandler["DataRow"]] = None
    """
    Called when the row is double-tapped.

    Not called for a tap on a cell with a tap handler of its own.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    on_secondary_tap: Optional[ControlEventHandler["DataRow"]] = None
    """
    Called when the row is tapped with a secondary button, such as a right-click.

    Not called for a tap on a cell with a tap handler of its own.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    on_secondary_tap_down: Optional[EventHandler[TapEvent["DataRow"]]] = None
    """
    Called when a secondary button, such as the right mouse button, goes down
    on the row, with the position of the pointer.

    Not called for a tap on a cell with a tap handler of its own.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    def __contains__(self, item):
        return item in self.cells


@control("DataTable")
class DataTable(LayoutControl):
    """
    A Material Design data table.

    Example:
    ```python
    ft.DataTable(
        columns=[
            ft.DataColumn(label=ft.Text("Name")),
            ft.DataColumn(label=ft.Text("Role")),
        ],
        rows=[
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text("Alice")),
                    ft.DataCell(ft.Text("Engineer")),
                ]
            ),
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text("Bob")),
                    ft.DataCell(ft.Text("Designer")),
                ]
            ),
        ],
    )
    ```

    Note:
        A table with 100 or more rows builds only the rows near the visible part
        of the page, so it loads and scrolls quickly with thousands of rows. This
        needs every row to be the same height, which is the default (when
        :attr:`data_row_min_height` equals :attr:`data_row_max_height`), and
        either all rows or none to handle :attr:`~flet.DataRow.on_select_change`.
        Its columns are as wide as the header, the widest texts of each column,
        and the rows shown so far: a column whose widest cell isn't a `Text`
        widens when that cell scrolls into view.

        Controls in rows that aren't built have no widget yet, so methods such
        as `focus()`, scrolling to their `key`, and `autofocus` don't work on
        them until their row scrolls into view. Set
        :attr:`build_rows_on_demand` to `False` to build every row.

        In scrolling mode, rows can have different heights
        (:attr:`flet.DataRow.height`), but rows are built on demand only while
        :attr:`fixed_top_rows` is 1 or more.

    The table has two layout modes:

    - **Default** (:attr:`scroll` not set): the table is as big as its content and
      scrolls with its parent, such as a scrolling :class:`~flet.Column`. Each
      column is as wide as its widest cell, or its :attr:`flet.DataColumn.width`.
    - **Scrolling** (:attr:`scroll` set): the table fills its parent and scrolls
      itself in both directions, with a fixed header row
      (:attr:`fixed_top_rows`) and optional fixed left columns
      (:attr:`fixed_left_columns`). Columns share the table width by their
      :attr:`flet.DataColumn.size`, or have a fixed
      :attr:`flet.DataColumn.width`. The table needs a bounded height: set
      :attr:`~flet.Control.expand`, or :attr:`height`.
    """

    columns: list[DataColumn]
    """
    A list of :class:`~flet.DataColumn` controls describing table columns.

    Raises:
        ValueError: If there are no visible :attr:`columns`.
    """

    rows: list[DataRow] = field(default_factory=list)
    """
    A list of :class:`~flet.DataRow` controls defining table rows.

    Raises:
        ValueError: If any visible row does not contain exactly as many visible
            :class:`~flet.DataCell`s as there are visible :attr:`columns`.
    """

    sort_ascending: bool = False
    """
    Whether the column mentioned in :attr:`sort_column_index`, if any, is sorted in \
    ascending order.

    If `True`, the order is ascending (meaning the rows with the smallest values for
    the current sort column are first in the table).

    If `False`, the order is descending (meaning the rows with the smallest values for
    the current sort column are last in the table).
    """

    show_checkbox_column: bool = False
    """
    Whether the control should display checkboxes for selectable rows.

    If `True`, a checkbox will be placed at the beginning of each row that is
    selectable. However, if :attr:`flet.DataRow.on_select_change`
    is not set for any row, checkboxes will not be placed, even if this value is `True`.

    If `False`, all rows will not display a checkbox.
    """

    sort_column_index: Optional[int] = None
    """
    The current primary sort key's column.

    If specified, indicates that the indicated column is the column by which the data
    is sorted. The number must correspond to the index of the relevant column in
    :attr:`columns`.

    Setting this will cause the relevant column to have a sort indicator displayed.

    When this is `None`, it implies that the table's sort order does not correspond to
    any of the columns.

    Raises:
        ValueError: If it is out of range relative to the visible :attr:`columns`.
    """

    show_bottom_border: bool = False
    """
    Whether a border at the bottom of the table is displayed.

    By default, a border is not shown at the bottom to allow for a border around the
    table defined by decoration.
    """

    border: Optional[Border] = None
    """
    The border around the table.
    """

    border_radius: Optional[BorderRadiusValue] = None
    """
    Border corners.
    """

    horizontal_lines: Optional[BorderSide] = None
    """
    Set the color and width of horizontal lines between rows.
    """

    vertical_lines: Optional[BorderSide] = None
    """
    Set the color and width of vertical lines between columns.
    """

    checkbox_horizontal_margin: Optional[Number] = None
    """
    Horizontal margin around the checkbox, if it is displayed.
    """

    column_spacing: Optional[Number] = None
    """
    The horizontal margin between the contents of each data column.
    """

    data_row_color: Optional[ControlStateValue[ColorValue]] = None
    """
    The background color for the data rows.

    The effective background color can be made to depend on the
    :class:`~flet.ControlState` state, i.e. if the row is selected, pressed, hovered,
    focused, disabled or enabled. The color is painted as an overlay to the row.
    To make sure that the row's InkWell is visible (when pressed, hovered and focused),
    it is recommended to use a translucent background color.
    """

    data_row_min_height: Annotated[
        Optional[Number],
        V.le_field("data_row_max_height"),
    ] = None
    """
    The minimum height of each row (excluding the row that contains column headings).

    Defaults to `48.0`.

    Raises:
        ValueError: If it is not less than or equal to :attr:`data_row_max_height`.
    """

    data_row_max_height: Annotated[
        Optional[Number],
        V.ge_field("data_row_min_height"),
    ] = None
    """
    The maximum height of each row (excluding the row that contains column headings).
    Set to `float("inf")` for the height of each row to adjust automatically with its
    content.

    Defaults to `48.0`.

    Raises:
        ValueError: If it is not greater than or equal to :attr:`data_row_min_height`.
    """

    data_text_style: Optional[TextStyle] = None
    """
    The text style of the data :attr:`rows`.
    """

    bgcolor: Optional[ColorValue] = None
    """
    The background color for this table.
    """

    gradient: Optional[Gradient] = None
    """
    The background gradient of this table.
    """

    divider_thickness: Annotated[
        Number,
        V.ge(0),
    ] = 1.0
    """
    The width of the divider that appears between :attr:`rows`.

    Raises:
        ValueError: If it is not greater than or equal to `0`.
    """

    heading_row_color: Optional[ControlStateValue[ColorValue]] = None
    """
    The background color for the heading row.

    The effective background color can be made to depend on the
    :class:`~flet.ControlState` state, i.e. if the row is pressed, hovered,
    focused when sorted. The color is painted as an overlay to the row. To make sure
    that the row's InkWell is visible (when pressed, hovered and focused), it is
    recommended to use a translucent color.
    """

    heading_row_height: Optional[Number] = None
    """
    The height of the heading row.
    """

    heading_text_style: Optional[TextStyle] = None
    """
    The text style for the heading row.
    """

    horizontal_margin: Optional[Number] = None
    """
    The horizontal margin between the edges of this table and the content in the first \
    and last cells of each row.

    When a checkbox is displayed, it is also the margin between the checkbox the
    content in the first data column.
    """

    clip_behavior: ClipBehavior = ClipBehavior.NONE
    """
    Defines how the contents of this table are clipped.
    """

    build_rows_on_demand: bool = True
    """
    Whether a table with 100 or more rows builds only the rows near the visible \
    part of the page.

    Set to `False` to build every row up front, so that every control in the
    table has a widget, at the cost of a slower load for long tables.
    """

    on_select_all: Optional[ControlEventHandler["DataTable"]] = None
    """
    Invoked when the user selects or unselects every row, using the checkbox in the \
    heading row.

    If this is `None`, then the :attr:`flet.DataRow.on_select_change`
    callback of every :attr:`rows` of this table is invoked appropriately instead.

    Tip:
        To control whether a particular row is selectable or not, see
        :attr:`flet.DataRow.on_select_change`. This callback is only relevant if
        any row is selectable.
    """

    scroll: Optional[ScrollMode] = None
    """
    Turns on scrolling mode and sets how its scroll bars show.

    If set, the table fills its parent and scrolls itself, with a fixed header
    row. It then needs a bounded height: inside a scrolling
    :class:`~flet.Column`, set :attr:`~flet.Control.expand` or :attr:`height`.

    If not set (the default), the table is as big as its content and scrolls
    with its parent.
    """

    empty: Optional[Control] = None
    """
    A control shown under the heading row when the table has no :attr:`rows`.
    """

    fixed_top_rows: Annotated[int, V.ge(0)] = 1
    """
    The number of rows, counting the heading row, that stay at the top while the \
    table scrolls.

    Raises:
        ValueError: If it is negative.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    fixed_left_columns: Annotated[int, V.ge(0)] = 0
    """
    The number of columns, counting the checkbox column if shown, that stay on the \
    left while the table scrolls.

    Raises:
        ValueError: If it is negative.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    fixed_columns_color: Optional[ColorValue] = None
    """
    The background color of the fixed left columns.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    fixed_corner_color: Optional[ColorValue] = None
    """
    The background color of the cells that are in both the fixed top rows and the \
    fixed left columns.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    bottom_padding: Optional[Number] = None
    """
    Space after the last row, inside the scrolling area.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    min_content_width: Optional[Number] = None
    """
    The width the columns keep when the table is narrower: below it, the table \
    scrolls horizontally.

    Unlike :attr:`min_width`, which sets the minimum width of the table itself,
    this sets the width of its content.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    sm_ratio: Annotated[Number, V.gt(0)] = 0.67
    """
    How wide a :attr:`flet.DataColumnSize.S` column is, relative to a
    :attr:`flet.DataColumnSize.M` one.

    Raises:
        ValueError: If it is not greater than `0`.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    lm_ratio: Annotated[Number, V.gt(0)] = 1.2
    """
    How wide a :attr:`flet.DataColumnSize.L` column is, relative to a
    :attr:`flet.DataColumnSize.M` one.

    Raises:
        ValueError: If it is not greater than `0`.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    show_heading_checkbox: bool = True
    """
    Whether the heading row shows the checkbox that selects every row.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    heading_checkbox_theme: Optional[CheckboxTheme] = None
    """
    The theme of the heading row's checkbox.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    data_row_checkbox_theme: Optional[CheckboxTheme] = None
    """
    The theme of the checkboxes in the data rows.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    checkbox_alignment: Optional[Alignment] = None
    """
    The alignment of the checkboxes in the checkbox column.

    Defaults to :attr:`flet.Alignment.CENTER`.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    sort_arrow_icon: Optional[IconData] = None
    """
    The icon of the sort arrow in the heading of the sorted column.

    Defaults to :attr:`flet.Icons.ARROW_UPWARD`.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    sort_arrow_icon_color: Optional[ColorValue] = None
    """
    The color of the sort arrow.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    sort_arrow_animation_duration: Optional[DurationValue] = None
    """
    How long the sort arrow takes to turn when the sort order changes.

    Defaults to 150 milliseconds.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    heading_row_decoration: Optional[BoxDecoration] = None
    """
    The decoration painted behind the heading row.

    Note:
        Used only in scrolling mode, when :attr:`flet.DataTable.scroll` is set.
    """

    def __contains__(self, item):
        return item in self.columns + self.rows

    def before_update(self):
        super().before_update()
        visible_columns_count = len(
            list(filter(lambda column: column.visible, self.columns))
        )
        visible_rows = [
            row for row in self.rows if isinstance(row, DataRow) and row.visible
        ]
        if visible_columns_count == 0:
            raise ValueError("columns must contain at minimum one visible DataColumn")
        if not all(
            [
                len([c for c in row.cells if c.visible]) == visible_columns_count
                for row in visible_rows
            ]
        ):
            raise ValueError(
                f"each visible DataRow must contain exactly as many visible DataCells "
                f"as there are visible DataColumns ({visible_columns_count})"
            )
        if self.sort_column_index is not None and not (
            0 <= self.sort_column_index < visible_columns_count
        ):
            raise ValueError(
                f"sort_column_index ({self.sort_column_index}) must be greater than or "
                f"equal to 0 and less than the "
                f"number of visible columns ({visible_columns_count})"
            )
