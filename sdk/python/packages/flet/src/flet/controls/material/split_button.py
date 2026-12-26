from dataclasses import field
from typing import Annotated, Optional

from flet.controls.base_control import ClientPolicy, control
from flet.controls.buttons import ButtonSizeVariant, ButtonVariant
from flet.controls.control import Control
from flet.controls.control_event import ControlEventHandler
from flet.controls.icon_data import IconData
from flet.controls.layout_control import LayoutControl
from flet.controls.material.popup_menu_button import PopupMenuItem
from flet.controls.types import IconDataOrControl, StrOrControl
from flet.utils.validation import V, ValidationRules

__all__ = ["SplitButton"]


@control("SplitButton")
class SplitButton(LayoutControl):
    """
    A Material 3 Expressive button with a main action, and a menu of related actions.

    ```python
    ft.SplitButton(
        content="Send",
        icon=ft.Icons.SEND,
        items=[
            ft.PopupMenuItem("Schedule send", icon=ft.Icons.SCHEDULE),
            ft.PopupMenuItem("Save draft", icon=ft.Icons.DRAFTS),
        ],
    )
    ```
    """

    content: Optional[StrOrControl] = None
    """
    The label of the main action.

    Raises:
        ValueError: If neither it nor :attr:`icon` is set and visible.
    """

    icon: Optional[IconDataOrControl] = None
    """
    The icon shown before :attr:`content`.

    Raises:
        ValueError: If neither it nor :attr:`content` is set and visible.
    """

    items: list[PopupMenuItem] = field(default_factory=list)
    """
    The actions in the menu.

    The menu button is disabled when there are none.
    """

    variant: ButtonVariant = ButtonVariant.FILLED
    """
    The color roles of this button.
    """

    size: ButtonSizeVariant = ButtonSizeVariant.SMALL
    """
    The size of this button.
    """

    on_click: Annotated[
        Optional[ControlEventHandler["SplitButton"]], ClientPolicy.ENABLED_ONLY
    ] = None
    """
    Called when the main action is clicked.

    A click on a menu item calls its :attr:`~flet.PopupMenuItem.on_click`.
    """

    on_open: Annotated[
        Optional[ControlEventHandler["SplitButton"]], ClientPolicy.ENABLED_ONLY
    ] = None
    """
    Called when the menu opens.
    """

    on_close: Optional[ControlEventHandler["SplitButton"]] = None
    """
    Called when the menu closes, whether an item was chosen or not.
    """

    __validation_rules__: ValidationRules = (
        V.ensure(
            lambda ctrl: (
                isinstance(ctrl.icon, IconData)
                or (isinstance(ctrl.icon, Control) and ctrl.icon.visible)
                or isinstance(ctrl.content, str)
                or (isinstance(ctrl.content, Control) and ctrl.content.visible)
            ),
            message="at least icon or content must be set and visible",
        ),
    )
