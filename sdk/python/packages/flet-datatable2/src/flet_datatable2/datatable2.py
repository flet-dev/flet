from dataclasses import field
from typing import Optional

import flet as ft
from flet.utils.deprecated import deprecated_class

__all__ = ["DataTable2"]


@deprecated_class(
    reason="Use ft.DataTable(scroll=ft.ScrollMode.AUTO) instead.",
    docs_reason="Use :class:`~flet.DataTable` with :attr:`~flet.DataTable.scroll` "
    "set instead.",
    version="1.2.0",
    delete_version="1.5.0",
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
    - :attr:`bottom_margin` to :attr:`~flet.DataTable.bottom_padding`;
    - :attr:`visible_horizontal_scroll_bar` and :attr:`visible_vertical_scroll_bar`
      to :attr:`~flet.DataTable.scroll`.

    Every other property has the same name on :class:`~flet.DataTable`.
    """

    scroll: Optional[ft.ScrollMode] = ft.ScrollMode.AUTO
    """
    How the table's scroll bars show.
    """

    data_row_height: Optional[ft.Number] = field(default=None, metadata={"skip": True})
    """
    The height of each data row.

    Use :attr:`flet.DataTable.data_row_min_height` instead.
    """

    min_width: Optional[ft.Number] = field(
        default=None, kw_only=True, metadata={"skip": True}
    )
    """
    The width the columns keep when the table is narrower: below it, the table
    scrolls horizontally.

    Use :attr:`flet.DataTable.min_content_width` instead.
    """

    bottom_margin: Optional[ft.Number] = field(default=None, metadata={"skip": True})
    """
    Space after the last row.

    Use :attr:`flet.DataTable.bottom_padding` instead.
    """

    visible_horizontal_scroll_bar: Optional[bool] = field(
        default=None, metadata={"skip": True}
    )
    """
    Whether the horizontal scroll bar always shows.

    Use :attr:`flet.DataTable.scroll` set to :attr:`flet.ScrollMode.ALWAYS`
    instead.
    """

    visible_vertical_scroll_bar: Optional[bool] = field(
        default=None, metadata={"skip": True}
    )
    """
    Whether the vertical scroll bar always shows.

    Use :attr:`flet.DataTable.scroll` set to :attr:`flet.ScrollMode.ALWAYS`
    instead.
    """

    def before_update(self):
        if self.data_row_height is not None:
            self.data_row_min_height = self.data_row_height
            self.data_row_max_height = self.data_row_height
        if self.min_width is not None:
            self.min_content_width = self.min_width
        if self.bottom_margin is not None:
            self.bottom_padding = self.bottom_margin
        if self.visible_horizontal_scroll_bar or self.visible_vertical_scroll_bar:
            self.scroll = ft.ScrollMode.ALWAYS
        super().before_update()
