from dataclasses import field
from typing import Optional

import flet as ft
from flet.utils.deprecated import deprecated_class

from ._compat import legacy_positional

__all__ = ["DataTable2"]


@deprecated_class(
    reason="Use ft.DataTable(scroll=ft.ScrollMode.AUTO) instead.",
    docs_reason="Use :class:`~flet.DataTable` with :attr:`~flet.DataTable.scroll` "
    "set instead.",
    version="1.2.0",
    delete_version="1.5.0",
)
@legacy_positional(
    "min_width",
    "columns",
    "rows",
    "sort_ascending",
    "show_checkbox_column",
    "sort_column_index",
    "show_bottom_border",
    "border",
    "border_radius",
    "horizontal_lines",
    "vertical_lines",
    "checkbox_horizontal_margin",
    "column_spacing",
    "data_row_color",
    "data_text_style",
    "bgcolor",
    "gradient",
    "divider_thickness",
    "heading_row_color",
    "heading_row_height",
    "heading_text_style",
    "horizontal_margin",
    "clip_behavior",
    "build_rows_on_demand",
    "on_select_all",
    "empty",
    "bottom_margin",
    "lm_ratio",
    "sm_ratio",
    "fixed_left_columns",
    "fixed_top_rows",
    "fixed_columns_color",
    "fixed_corner_color",
    "sort_arrow_icon_color",
    "show_heading_checkbox",
    "heading_checkbox_theme",
    "data_row_checkbox_theme",
    "sort_arrow_icon",
    "sort_arrow_animation_duration",
    "visible_horizontal_scroll_bar",
    "visible_vertical_scroll_bar",
    "checkbox_alignment",
    "data_row_height",
)
@ft.control
class DataTable2(ft.DataTable):
    """
    A :class:`~flet.DataTable` in scrolling mode.

    `DataTable2` sends a :class:`~flet.DataTable` with :attr:`~flet.DataTable.scroll`
    set, and maps its renamed properties:

    - :attr:`data_row_height` to :attr:`~flet.DataTable.data_row_min_height` and
      :attr:`~flet.DataTable.data_row_max_height`;
    - :attr:`min_width` to :attr:`~flet.DataTable.min_content_width`;
    - :attr:`bottom_margin` to :attr:`~flet.DataTable.bottom_padding`.

    The two legacy scroll bar flags override visibility on their respective axes.

    Every other property has the same name on :class:`~flet.DataTable`.
    """

    columns: list[ft.DataColumn] = field(default_factory=list)
    """The columns displayed in the table."""

    scroll: Optional[ft.ScrollMode] = ft.ScrollMode.AUTO
    """
    How the table's scroll bars show.
    """

    data_row_height: Optional[ft.Number] = None
    """
    The height of each data row.

    Use :attr:`flet.DataTable.data_row_min_height` instead.
    """

    min_width: Optional[ft.Number] = field(default=None, kw_only=True)
    """
    The width the columns keep when the table is narrower: below it, the table
    scrolls horizontally.

    Use :attr:`flet.DataTable.min_content_width` instead.
    """

    bottom_margin: Optional[ft.Number] = None
    """
    Space after the last row.

    Use :attr:`flet.DataTable.bottom_padding` instead.
    """

    visible_horizontal_scroll_bar: Optional[bool] = None
    """
    Whether the horizontal scroll bar always shows.

    :attr:`flet.DataTable.scroll` controls the default for both axes.
    """

    visible_vertical_scroll_bar: Optional[bool] = None
    """
    Whether the vertical scroll bar always shows.

    :attr:`flet.DataTable.scroll` controls the default for both axes.
    """

    def init(self):
        super().init()
        # This shim uses min_width for scrolling content, like the old extension.
        self._internals["skip_properties"] = ["min_width"]
