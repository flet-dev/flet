from dataclasses import field
from typing import Annotated, Optional, Union

from flet.controls.action_control import ActionControl
from flet.controls.adaptive_control import AdaptiveControl
from flet.controls.base_control import ClientPolicy, control
from flet.controls.buttons import ButtonStyle
from flet.controls.control import Control
from flet.controls.control_event import ControlEventHandler
from flet.controls.icon_data import IconData
from flet.controls.layout_control import LayoutControl
from flet.controls.types import (
    ClipBehavior,
    ColorValue,
    IconDataOrControl,
    Number,
    StrOrControl,
    Url,
)
from flet.utils.validation import V, ValidationRules

__all__ = ["Button"]


@control("Button")
class Button(LayoutControl, AdaptiveControl, ActionControl):
    """
    A material button.

    It supports various styles, colors, event handlers for user interaction,
    and can be used to display text, icons, etc.

    Example:
    ```python
    ft.Button(content="Enabled button")
    ft.Button(content="Disabled button", disabled=True)
    ```
    """

    content: Optional[StrOrControl] = None
    """
    The button's label.
    Typically a :class:`~flet.Text` control or a string.
    If a string is provided, it will be wrapped in a :class:`~flet.Text` control.

    Raises:
        ValueError: If neither `content` nor :attr:`icon`
            (string or visible control) is provided.
    """

    icon: Optional[IconDataOrControl] = None
    """
    The icon to display inside the button.
    Typically an :class:`~flet.Icon` control or an `IconData`.
    If an `IconData` is provided, it will be wrapped in an :class:`~flet.Icon` control.

    Raises:
        ValueError: If neither `icon` nor :attr:`content`
            (string or visible control) is provided.
    """
    icon_color: Optional[ColorValue] = None
    """
    The color of the icon.
    If not specified, defaults to the current foreground color.
    """

    color: Optional[ColorValue] = field(default=None, metadata={"skip": True})
    """
    The button's foreground color.
    If not specified, defaults to the theme's primary color.
    """

    bgcolor: Optional[ColorValue] = field(default=None, metadata={"skip": True})
    """
    The button's background color.
    If not specified, defaults to the theme's primary color.
    """

    elevation: Number = field(default=1, metadata={"skip": True})
    """
    The button's elevation.
    If not specified, defaults to `1`.
    """

    style: Optional[ButtonStyle] = field(default=None, metadata={"skip": True})
    """
    The button's style.
    """

    autofocus: bool = False
    """
    Whether this button should be focused initially.
    """

    clip_behavior: Optional[ClipBehavior] = None
    """
    The button's clip behavior.
    """

    url: Optional[Union[str, Url]] = None
    """
    The URL to open when the button is clicked.
    """

    on_click: Annotated[
        Optional[ControlEventHandler["Button"]], ClientPolicy.ENABLED_ONLY
    ] = None
    """
    Called when the button is clicked.
    """

    on_long_press: Annotated[
        Optional[ControlEventHandler["Button"]],
        ClientPolicy.ENABLED_ONLY,
    ] = None
    """
    Called when the button is long-pressed.
    """

    on_hover: Optional[ControlEventHandler["Button"]] = None
    """
    Called when the button is hovered.
    """

    on_focus: Optional[ControlEventHandler["Button"]] = None
    """
    Called when the button is focused.
    """

    on_blur: Optional[ControlEventHandler["Button"]] = None
    """
    Called when the button loses focus.
    """

    selected: Optional[bool] = None
    """
    Whether this button is selected.

    If set, this is a toggle button: it shows its state, and :attr:`on_click` should
    change it. If `None`, this is a normal button.

    Note:
        The default colors and shape show the state only when
        :attr:`flet.Theme.style_variant` is
        :attr:`flet.StyleVariant.MATERIAL3_EXPRESSIVE`. In both styles,
        :attr:`style` can use :attr:`flet.ControlState.SELECTED`.
    """

    __validation_rules__: ValidationRules = (
        V.ensure(
            lambda ctrl: (
                (
                    isinstance(ctrl.icon, IconData)
                    or (isinstance(ctrl.icon, Control) and ctrl.icon.visible)
                )
                or (
                    isinstance(ctrl.content, str)
                    or (isinstance(ctrl.content, Control) and ctrl.content.visible)
                )
            ),
            message=(
                "at least icon or content (string or visible Control) must be provided"
            ),
        ),
    )

    def before_update(self):
        super().before_update()
        if (
            self.style is not None
            or self.color is not None
            or self.bgcolor is not None
            or self.elevation != 1
        ):
            self._internals["style"] = (self.style or ButtonStyle()).copy(
                color=self.color,
                bgcolor=self.bgcolor,
                # Its default must not override the style's elevation.
                elevation=self.elevation if self.elevation != 1 else None,
            )
        else:
            self._internals.pop("style", None)

    async def focus(self):
        """Requests focus for this control."""
        await self._invoke_method("focus")
