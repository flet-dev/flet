from dataclasses import field
from typing import Annotated, Optional

from flet.controls.base_control import ClientPolicy, control
from flet.controls.control import Control
from flet.controls.dialog_control import DialogControl
from flet.controls.padding import PaddingValue
from flet.controls.types import ColorValue, Number

__all__ = ["CupertinoBottomSheet"]


@control("CupertinoBottomSheet")
class CupertinoBottomSheet(DialogControl):
    """
    An iOS-style popup that slides up from the bottom of the screen, with the
    page dimmed behind it.

    Open it with [`Page.show_dialog`][flet.BasePage.show_dialog] and close it with
    [`Page.pop_dialog`][flet.BasePage.pop_dialog].

    :attr:`content` is shown as it is, so a control that draws its own surface,
    such as a :class:`~flet.CupertinoActionSheet`, keeps its look.

    Setting :attr:`height`, :attr:`padding` or :attr:`bgcolor` places
    :attr:`content` on a sheet: a box with a background that stays above the
    on-screen keyboard and the bottom safe area. Use it for a picker, such as
    :class:`~flet.CupertinoDatePicker`, which fills all the height it is given,
    and for content with a text field, which the keyboard would otherwise cover.

    Example:
    ```python
    page.show_dialog(
        ft.CupertinoBottomSheet(
            height=216,
            padding=ft.Padding.only(top=6),
            content=ft.CupertinoDatePicker(),
        )
    )
    ```
    """

    open: Annotated[bool, ClientPolicy.WRITABLE] = field(default=False, kw_only=True)

    content: Control
    """
    The control to be displayed in this bottom sheet.
    """

    modal: bool = False
    """
    Whether this bottom sheet stays open when the user taps outside of it.
    """

    bgcolor: Optional[ColorValue] = None
    """
    The background color of the sheet.

    Setting it places :attr:`content` on a sheet. If `None` and :attr:`height` or
    :attr:`padding` is set, :attr:`flet.CupertinoColors.SYSTEM_BACKGROUND` is used.
    """

    height: Optional[Number] = None
    """
    The height of the sheet.

    Setting it places :attr:`content` on a sheet. If `None`, the sheet takes the
    height of :attr:`content`.
    """

    padding: Optional[PaddingValue] = None
    """
    The padding between the sheet's edges and :attr:`content`.

    Setting it places :attr:`content` on a sheet.
    """
