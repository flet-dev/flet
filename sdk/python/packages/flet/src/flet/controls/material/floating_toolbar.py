from typing import Annotated, Optional

from flet.controls.alignment import Axis
from flet.controls.base_control import control
from flet.controls.control import Control
from flet.controls.layout_control import LayoutControl
from flet.controls.types import ColorValue, Number
from flet.utils.validation import V

__all__ = ["FloatingToolbar"]


@control("FloatingToolbar")
class FloatingToolbar(LayoutControl):
    """
    A Material 3 Expressive toolbar that floats over the page and holds its most used \
    actions.

    To float it over a page, make it the page's
    :attr:`~flet.Page.floating_action_button` with a centered
    :attr:`~flet.Page.floating_action_button_location`, or place it in a
    :class:`~flet.Stack`.

    ```python
    ft.FloatingToolbar(
        controls=[
            ft.IconButton(ft.Icons.FORMAT_BOLD),
            ft.IconButton(ft.Icons.FORMAT_ITALIC),
            ft.IconButton(ft.Icons.FORMAT_UNDERLINED),
        ],
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD),
    )
    ```
    """

    controls: Annotated[
        list[Control],
        V.visible_controls(min_count=1),
    ]
    """
    The actions in this toolbar, typically :class:`~flet.IconButton` controls.

    Raises:
        ValueError: If it does not contain at least one visible control.
    """

    floating_action_button: Optional[Control] = None
    """
    The main action, shown next to this toolbar.

    Typically a :class:`~flet.FloatingActionButton`.
    """

    expanded: bool = True
    """
    Whether the :attr:`controls` are shown.

    Set it to `False`, for example while the user scrolls down, to leave only the
    :attr:`floating_action_button`.
    """

    direction: Axis = Axis.HORIZONTAL
    """
    The direction in which this toolbar lays out its :attr:`controls`.
    """

    vibrant: bool = False
    """
    Whether to use more colorful roles, for more emphasis.
    """

    bgcolor: Optional[ColorValue] = None
    """
    The background color of this toolbar.

    Defaults to :attr:`flet.ColorScheme.surface_container`, or to
    :attr:`flet.ColorScheme.primary_container` when :attr:`vibrant` is `True`.
    """

    elevation: Annotated[Optional[Number], V.ge(0)] = None
    """
    The elevation of this toolbar.

    Defaults to `1` with a :attr:`floating_action_button`, or to `0` without one.

    Raises:
        ValueError: If it is not greater than or equal to `0`, when set.
    """
