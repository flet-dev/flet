from dataclasses import field
from typing import Annotated, Optional

from flet.controls.base_control import ClientPolicy, control
from flet.controls.control import Control
from flet.controls.dialog_control import DialogControl
from flet.controls.types import ColorValue, Number
from flet.utils.validation import V

__all__ = ["CupertinoSheet"]


@control("CupertinoSheet")
class CupertinoSheet(DialogControl):
    """
    An iOS-style sheet that slides up from the bottom of the screen and stops below
    its top edge.

    While it is open, the page behind it moves down and shrinks, so this sheet looks
    stacked on top of the page. The user closes it by dragging it down.

    Open it with :meth:`flet.BasePage.show_dialog` and close it with
    :meth:`flet.BasePage.pop_dialog`.

    Example:
    ```python
    sheet = ft.CupertinoSheet(
        show_drag_handle=True,
        content=ft.Column(
            controls=[
                ft.Text("Sheet content"),
                ft.CupertinoButton("Close", on_click=lambda _: page.pop_dialog()),
            ],
        ),
    )
    page.show_dialog(sheet)
    ```
    """

    open: Annotated[bool, ClientPolicy.WRITABLE] = field(default=False, kw_only=True)

    content: Control
    """
    The control to be displayed in this sheet.

    Note:
        With touch input, dragging a scrollable control in it, such as
        :class:`~flet.ListView`, scrolls that control instead of closing this sheet.
        Dragging a part that doesn't scroll, or dragging with a mouse, closes it.
    """

    bgcolor: Optional[ColorValue] = None
    """
    The background color of this sheet.

    Defaults to :attr:`flet.CupertinoColors.SYSTEM_BACKGROUND`.
    """

    enable_drag: bool = True
    """
    Whether the user can close this sheet by dragging it down.

    A change applies the next time this sheet opens.
    """

    show_drag_handle: bool = False
    """
    Whether to show a drag handle at the top of this sheet.

    The handle is drawn over the top of :attr:`content`; a :class:`~flet.SafeArea`
    in :attr:`content` keeps its content below it.

    A change applies the next time this sheet opens.
    """

    top_gap: Annotated[
        Optional[Number],
        V.between(0.0, 0.9),
    ] = None
    """
    The gap between the top of the screen and the top of this sheet, as a fraction of
    the screen height.

    For example, `0.0` makes this sheet reach the top of the screen and `0.9` makes it
    cover only the bottom 10% of the screen. If `None`, the gap is `0.08`.

    A change applies the next time this sheet opens.

    Note:
        When it is set, the page behind this sheet keeps its size and position.

    Raises:
        ValueError: If it is not between `0.0` and `0.9`, inclusive.
    """

    has_platform_views: bool = False
    """
    Whether this sheet, or the page behind it, shows a native platform view, such as
    a `WebView` or an ad.

    Set it to `True` when it does on iOS and macOS, or when it shows an ad on Android,
    so the native view moves with the rest of the page while this sheet opens and
    closes.

    A change applies the next time this sheet opens.
    """
