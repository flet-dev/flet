from typing import Annotated, Optional

from flet.controls.base_control import ClientPolicy, control
from flet.controls.control import Control
from flet.controls.control_event import ControlEventHandler
from flet.controls.layout_control import LayoutControl
from flet.controls.types import IconDataOrControl, StrOrControl
from flet.utils.validation import V

__all__ = ["FloatingActionButtonMenu", "FloatingActionButtonMenuItem"]


@control("FloatingActionButtonMenuItem")
class FloatingActionButtonMenuItem(Control):
    """
    An action of a :class:`~flet.FloatingActionButtonMenu`.
    """

    content: StrOrControl
    """
    The label of this action.
    """

    icon: Optional[IconDataOrControl] = None
    """
    The icon shown before :attr:`content`.
    """

    on_click: Annotated[
        Optional[ControlEventHandler["FloatingActionButtonMenuItem"]],
        ClientPolicy.ENABLED_ONLY,
    ] = None
    """
    Called when this action is clicked.

    The menu closes by itself.
    """


@control("FloatingActionButtonMenu")
class FloatingActionButtonMenu(LayoutControl):
    """
    A Material 3 Expressive floating action button that opens a menu of two to six \
    related actions.

    It can be the :attr:`~flet.Page.floating_action_button` of a page, or be placed
    anywhere else. The menu opens over the page, toward the side with more space.

    ```python
    ft.FloatingActionButtonMenu(
        items=[
            ft.FloatingActionButtonMenuItem("Document", icon=ft.Icons.DESCRIPTION),
            ft.FloatingActionButtonMenuItem("Photo", icon=ft.Icons.PHOTO),
        ],
    )
    ```
    """

    items: Annotated[
        list[FloatingActionButtonMenuItem],
        V.visible_controls(min_count=1),
    ]
    """
    The actions in the menu.

    Raises:
        ValueError: If it does not contain at least one visible
            :class:`~flet.FloatingActionButtonMenuItem`.
    """

    icon: Optional[IconDataOrControl] = None
    """
    The icon of the button while the menu is closed.

    Defaults to :attr:`flet.Icons.ADD`.
    """

    open_icon: Optional[IconDataOrControl] = None
    """
    The icon of the button while the menu is open.

    Defaults to :attr:`flet.Icons.CLOSE`.
    """

    open: Annotated[bool, ClientPolicy.WRITABLE, ClientPolicy.ENABLED_ONLY] = False
    """
    Whether the menu is open.

    It is updated when the user opens or closes the menu.
    """

    on_change: Annotated[
        Optional[ControlEventHandler["FloatingActionButtonMenu"]],
        ClientPolicy.ENABLED_ONLY,
    ] = None
    """
    Called when the user opens or closes the menu.

    The :attr:`flet.Event.data` property of the event handler argument is the new value
    of :attr:`open`.
    """
