from dataclasses import field
from typing import Annotated, Optional

from flet.controls.base_control import ClientPolicy, control
from flet.controls.buttons import ButtonShapeVariant, ButtonSizeVariant, ButtonVariant
from flet.controls.control import Control
from flet.controls.control_event import ControlEventHandler
from flet.controls.icon_data import IconData
from flet.controls.layout_control import LayoutControl
from flet.controls.types import IconDataOrControl, Number, StrOrControl
from flet.utils.validation import V, ValidationRules

__all__ = ["ButtonGroup", "ButtonGroupItem"]


@control("ButtonGroupItem")
class ButtonGroupItem(Control):
    """
    A button of a :class:`~flet.ButtonGroup`.
    """

    content: Optional[StrOrControl] = None
    """
    The label of this button.

    Raises:
        ValueError: If neither it nor :attr:`icon` is set and visible.
    """

    icon: Optional[IconDataOrControl] = None
    """
    The icon shown before :attr:`content`.

    Raises:
        ValueError: If neither it nor :attr:`content` is set and visible.
    """

    selected_icon: Optional[IconDataOrControl] = None
    """
    Replaces :attr:`icon` while this button is selected.
    """

    value: Optional[str] = None
    """
    Identifies this button in :attr:`flet.ButtonGroup.selected`.

    Every button of a :attr:`~flet.ButtonGroup.selectable` group needs its own value.
    """

    variant: Optional[ButtonVariant] = None
    """
    The color roles of this button.

    Defaults to :attr:`flet.ButtonGroup.variant`.
    """

    on_click: Annotated[
        Optional[ControlEventHandler["ButtonGroupItem"]], ClientPolicy.ENABLED_ONLY
    ] = None
    """
    Called when this button is clicked.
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


def _has_unique_values(group: "ButtonGroup") -> bool:
    """Returns whether every button of a selectable `group` has its own value."""
    values = [item.value for item in group.items]
    return not group.selectable or (
        None not in values and len(set(values)) == len(values)
    )


@control("ButtonGroup")
class ButtonGroup(LayoutControl):
    """
    A Material 3 Expressive row of buttons that belong together.

    In a standard group, the button being pressed grows and its neighbors shrink. In a
    :attr:`connected` group the buttons keep their width, and only their corners change.
    A connected, :attr:`selectable` group replaces :class:`~flet.SegmentedButton` in
    Material 3 Expressive.

    ```python
    ft.ButtonGroup(
        connected=True,
        selectable=True,
        selected={"day"},
        items=[
            ft.ButtonGroupItem("Day", value="day"),
            ft.ButtonGroupItem("Week", value="week"),
            ft.ButtonGroupItem("Month", value="month"),
        ],
    )
    ```
    """

    items: Annotated[
        list[ButtonGroupItem],
        V.visible_controls(min_count=1),
    ]
    """
    The buttons of this group.

    Raises:
        ValueError: If it does not contain at least one visible
            :class:`~flet.ButtonGroupItem`.
        ValueError: If :attr:`selectable` is `True` and the items don't all have
            their own :attr:`~flet.ButtonGroupItem.value`.
    """

    connected: bool = False
    """
    Whether the buttons are joined into one shape.
    """

    variant: ButtonVariant = ButtonVariant.FILLED
    """
    The color roles of the buttons.
    """

    size: ButtonSizeVariant = ButtonSizeVariant.SMALL
    """
    The size of the buttons.
    """

    shape: ButtonShapeVariant = ButtonShapeVariant.ROUND
    """
    The shape of the buttons or, when :attr:`connected` is `True`, of the group's ends.
    """

    spacing: Annotated[Optional[Number], V.ge(0)] = None
    """
    The space between the buttons.

    Defaults to `2` when :attr:`connected` is `True`, or to a value from `8` to `18`
    that depends on :attr:`size`.

    Raises:
        ValueError: If it is not greater than or equal to `0`, when set.
    """

    selectable: bool = False
    """
    Whether clicking a button selects it.
    """

    allow_empty_selection: bool = False
    """
    Whether the last selected button can be unselected.
    """

    allow_multiple_selection: bool = False
    """
    Whether more than one button can be selected at a time.
    """

    selected: Annotated[set[str], ClientPolicy.WRITABLE, ClientPolicy.ENABLED_ONLY] = (
        field(default_factory=set)
    )
    """
    The :attr:`~flet.ButtonGroupItem.value` of each selected button.

    It is updated when the user selects or unselects a button.

    Raises:
        ValueError: If :attr:`selectable` is `True` and it violates the constraints
            defined by :attr:`allow_empty_selection` or
            :attr:`allow_multiple_selection`.
    """

    on_change: Annotated[
        Optional[ControlEventHandler["ButtonGroup"]], ClientPolicy.ENABLED_ONLY
    ] = None
    """
    Called when the user changes the selection.

    The :attr:`flet.Event.data` property of the event handler argument contains a list
    of the selected values, and :attr:`selected` holds them as a set.
    """

    __validation_rules__: ValidationRules = (
        V.ensure(
            _has_unique_values,
            message="each item of a selectable group must have its own value",
        ),
        V.ensure(
            lambda ctrl: (
                not ctrl.selectable
                or len(ctrl.selected) > 0
                or ctrl.allow_empty_selection
            ),
            message="allow_empty_selection must be True for selected to be empty",
        ),
        V.ensure(
            lambda ctrl: (
                not ctrl.selectable
                or len(ctrl.selected) < 2
                or ctrl.allow_multiple_selection
            ),
            message=(
                "allow_multiple_selection must be True for selected to "
                "have more than one item"
            ),
        ),
    )
