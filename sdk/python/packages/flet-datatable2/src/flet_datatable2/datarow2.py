from dataclasses import field
from typing import Optional

import flet as ft
from flet.utils.deprecated import deprecated_class

__all__ = ["DataRow2"]


@deprecated_class(
    reason="Use ft.DataRow instead: specific_row_height is now height.",
    docs_reason="Use :class:`~flet.DataRow` instead: `specific_row_height` is now "
    ":attr:`~flet.DataRow.height`.",
    version="1.2.0",
    delete_version="1.5.0",
)
@ft.control
class DataRow2(ft.DataRow):
    """
    A row of a :class:`~flet_datatable2.DataTable2`.

    `DataRow2` sends a :class:`~flet.DataRow`, with :attr:`specific_row_height`
    as :attr:`flet.DataRow.height`. Row decoration and tap events are now
    :class:`~flet.DataRow` properties.
    """

    specific_row_height: Optional[ft.Number] = field(
        default=None, metadata={"skip": True}
    )
    """
    The height of the row, in virtual pixels.

    Use :attr:`flet.DataRow.height` instead.
    """

    def before_update(self):
        if self.specific_row_height is not None:
            self.height = self.specific_row_height
        super().before_update()
