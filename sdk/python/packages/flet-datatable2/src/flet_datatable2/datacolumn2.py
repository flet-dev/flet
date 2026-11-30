from typing import Optional

import flet as ft
from flet.utils.deprecated import deprecated_class

from ._compat import legacy_positional

__all__ = ["DataColumn2", "DataColumnSize"]

DataColumnSize = ft.DataColumnSize
"""
Deprecated alias of :class:`flet.DataColumnSize`.
"""


@deprecated_class(
    reason="Use ft.DataColumn instead: fixed_width is now width.",
    docs_reason="Use :class:`~flet.DataColumn` instead: `fixed_width` is now "
    ":attr:`~flet.DataColumn.width`.",
    version="1.2.0",
    delete_version="1.5.0",
)
@legacy_positional(
    "label",
    "numeric",
    "heading_row_alignment",
    "on_sort",
    "fixed_width",
    "size",
)
@ft.control
class DataColumn2(ft.DataColumn):
    """
    A column of a :class:`~flet_datatable2.DataTable2`.

    `DataColumn2` sends a :class:`~flet.DataColumn`, with :attr:`fixed_width`
    as :attr:`flet.DataColumn.width`.
    """

    fixed_width: Optional[ft.Number] = None
    """
    The fixed width of the column, in virtual pixels.

    Use :attr:`flet.DataColumn.width` instead.
    """

    size: Optional[ft.DataColumnSize] = ft.DataColumnSize.S
    """
    The share of the table width the column gets, relative to other columns.
    """
