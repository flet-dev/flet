from dataclasses import field
from typing import Annotated, Optional

from flet.controls.base_control import ClientPolicy, control
from flet.controls.border_radius import BorderRadiusValue
from flet.controls.buttons import ButtonStyle
from flet.controls.control import Control
from flet.controls.control_event import ControlEventHandler
from flet.controls.control_state import ControlStateValue
from flet.controls.layout_control import LayoutControl
from flet.controls.material.form_field_control import InputBorder
from flet.controls.material.menu_bar import MenuStyle
from flet.controls.material.textfield import (
    InputFilter,
    TextCapitalization,
    TextInputAction,
)
from flet.controls.padding import PaddingValue
from flet.controls.text_style import TextStyle
from flet.controls.types import (
    ColorValue,
    IconDataOrControl,
    Number,
    StrOrControl,
    TextAlign,
)
from flet.utils.validation import V, ValidationRules

__all__ = ["Dropdown", "DropdownOption"]


@control("DropdownOption")
class DropdownOption(Control):
    """
    Represents an item in a dropdown.
    """

    key: Optional[str] = None
    """
    Option's key.

    If not specified :attr:`text` will be used as fallback.

    Raises:
        ValueError: If neither `key` nor :attr:`text` is provided.
    """

    text: Optional[str] = None
    """
    Option's display text.

    If not specified :attr:`key` will be used as fallback.

    Raises:
        ValueError: If neither :attr:`key` nor `text` is provided.
    """

    content: Optional[Control] = None
    """
    A `Control` to display in this option. If not specified, `text` will be used as \
    fallback, else `text` will be ignored.
    """

    leading_icon: Optional[IconDataOrControl] = None
    """
    An optional icon to display before the content or text.
    """

    trailing_icon: Optional[IconDataOrControl] = None
    """
    An optional icon to display after the content or text.
    """

    style: Optional[ButtonStyle] = None
    """
    Customizes this menu item's appearance.
    """

    __validation_rules__: ValidationRules = (
        V.ensure(
            lambda ctrl: ctrl.key is not None or ctrl.text is not None,
            message="key or text must be specified",
        ),
    )


Option = DropdownOption


@control("Dropdown")
class Dropdown(LayoutControl):
    """
    A dropdown control that allows users to select a single option from a list of \
    :attr:`options`.

    Without a :attr:`~flet.LayoutControl.width`, a dropdown is as wide as its
    widest option, except when its parent stretches it. It fills the width of a
    non-wrapping :class:`~flet.Column` or a :class:`~flet.View` with
    `horizontal_alignment=CrossAxisAlignment.STRETCH`, and the width of a
    vertical :class:`~flet.ListView`.

    Example:
    ```python
    ft.Dropdown(
        width=220,
        value="alice",
        options=[
            ft.DropdownOption(key="alice", text="Alice"),
            ft.DropdownOption(key="bob", text="Bob"),
        ],
    )
    ```
    """

    value: Annotated[
        Optional[str], ClientPolicy.WRITABLE, ClientPolicy.ENABLED_ONLY
    ] = None
    """
    The :attr:`flet.DropdownOption.key` of the dropdown :attr:`options`
    corresponding to the selected option.
    """

    options: list[DropdownOption] = field(default_factory=list)
    """
    A list of options to display in the dropdown.
    """

    text: Annotated[Optional[str], ClientPolicy.WRITABLE] = None
    """
    The text entered in the text field.
    """

    autofocus: bool = False
    """
    Whether the control will be selected as the initial focus. If there is more than \
    one control on a page with autofocus set, then the first one added to the page \
    will get focus.
    """

    text_align: TextAlign = TextAlign.START
    """
    The text align for the TextField of the Dropdown.
    """

    elevation: Optional[ControlStateValue[Optional[Number]]] = 8
    """
    The dropdown's menu elevation in various :class:`~flet.ControlState`
    states.
    """

    enable_filter: bool = False
    """
    Determine if the menu list can be filtered by the text input. Defaults to false.

    If set to true, dropdown menu will show a filtered list. The filtered list will
    contain items that match the text provided by the input field, with a
    case-insensitive comparison.
    """

    enable_search: bool = True
    """
    Determine if the first item that matches the text input can be highlighted.
    """

    editable: bool = False
    """
    Whether the dropdown allows editing of the text input field.
    """

    height: Optional[Number] = field(default=None, kw_only=True)
    """
    The height of the field, in virtual pixels.

    The text, the :attr:`leading_icon` and the trailing arrow are centered in
    the field, and any :attr:`helper_text` or :attr:`error_text` is shown below
    it. Below 48, the field is :attr:`dense`.

    Note:
        A field too short for its content, such as a floating :attr:`label`
        above the text under an underline :attr:`border`, is cut to this
        height, or grows to fit if it shows helper or error text.

        With Material 2 (:attr:`flet.Theme.use_material3` set to `False`), the
        trailing arrow doesn't have room for its icon below a height of about 42.
    """

    menu_height: Optional[Number] = None
    """
    The maximum height of the dropdown menu.

    A menu whose options need less height is shorter, and a menu whose options
    need more scrolls. If this is `None`, the menu shows as many options as fit
    on the screen.

    Note:
        With :attr:`menu_width` also set, the menu is exactly this tall.
    """

    menu_width: Optional[Number] = None
    """
    The width of the dropdown menu, narrower or wider than the field.

    If this is `None`, the menu is as wide as the field, or as its widest option
    if that is wider.

    Note:
        With a maximum height also set, by :attr:`menu_height` or the
        :attr:`~flet.MenuStyle.max_size` of :attr:`menu_style`, the menu is
        exactly that tall.
    """

    menu_style: Optional[MenuStyle] = None
    """
    The menu style that defines the visual attributes of the menu.

    The default width of the menu is set to the width of the text field.
    """

    expanded_insets: Optional[PaddingValue] = None
    """
    The insets for the expanded dropdown menu: the horizontal space it leaves
    on each side when :attr:`~flet.Control.expand` is set.
    """

    selected_suffix: Optional[Control] = None
    """
    A control to display after the selected item in the dropdown.
    """

    input_filter: Optional[InputFilter] = None
    """
    A filter to apply to the text input field.
    """

    capitalization: Optional[TextCapitalization] = None
    """
    Configures how the text input should be capitalized.
    """

    trailing_icon: Optional[IconDataOrControl] = None
    """
    An icon to display at the end of the text field.
    """

    leading_icon: Optional[IconDataOrControl] = None
    """
    An optional Icon at the front of the text input field inside the decoration box.

    If this is not null, the menu items will have extra paddings to
    be aligned with the text in the text field.
    """

    selected_trailing_icon: Optional[IconDataOrControl] = None
    """
    An optional icon at the end of the text field to indicate that the text field is \
    pressed.
    """

    bgcolor: Optional[ControlStateValue[ColorValue]] = None
    """
    The background color of the dropdown menu in various :class:`~flet.ControlState`
    states.
    """

    on_select: Annotated[
        Optional[ControlEventHandler["Dropdown"]], ClientPolicy.ENABLED_ONLY
    ] = None
    """
    Called when the selected item of this dropdown has changed.
    """

    on_text_change: Optional[ControlEventHandler["Dropdown"]] = None
    """
    Called when the :attr:`text` input of this dropdown has changed.
    """

    on_focus: Optional[ControlEventHandler["Dropdown"]] = None
    """
    Called when the control has received focus.
    """

    on_blur: Optional[ControlEventHandler["Dropdown"]] = None
    """
    Called when the control has lost focus.
    """

    # From FormField

    error_style: Optional[TextStyle] = None
    """
    The :class:`~flet.TextStyle` to use for :attr:`error_text`.
    """

    error_text: Optional[str] = None
    """
    Text that appears below the input border.

    If non-null, the border's color animates to red and the :attr:`helper_text` is
    not shown.
    """

    text_size: Optional[Number] = None
    """
    Text size in virtual pixels.
    """

    text_style: Optional[TextStyle] = None
    """
    The :class:`~flet.TextStyle` to use for text in input text field.
    """

    label: Optional[StrOrControl] = None
    """
    Optional text that describes the input field.

    When the input field is empty and unfocused, the label is displayed on top of the
    input field (i.e., at the same location on the screen where text may be entered in
    the input field). When the input field receives focus (or if the field is
    non-empty) the label moves above, either vertically adjacent to, or to the center
    of the input field.
    """

    label_style: Optional[TextStyle] = None
    """
    The :attr:`label`'s text style.
    """

    border: Optional[ControlStateValue[InputBorder]] = None
    """
    The border drawn around the decorated input area.

    Accepts a single :class:`~flet.InputBorder` or a dictionary mapping
    :class:`~flet.ControlState`s to :class:`~flet.InputBorder`s. Supported
    state keys are :attr:`flet.ControlState.DEFAULT`,
    :attr:`flet.ControlState.FOCUSED`, :attr:`flet.ControlState.ERROR`,
    and :attr:`flet.ControlState.DISABLED`.

    A single border defines the shape for all states. If its `side` is unset,
    the Material theme resolves the border color and weight per state (for
    example, the focused border uses the theme's primary color); an explicit
    `side` applies to the enabled state while the other states remain
    theme-resolved.

    In the dictionary form, the `DEFAULT` entry behaves like the single form,
    and each state entry without an explicit `side` falls back to the `DEFAULT`
    entry's `side`, if set.
    """

    border_radius: Annotated[
        Optional[BorderRadiusValue],
        V.deprecated(
            "border",
            version="1.0.0",
            delete_version="1.3.0",
            reason="Use border=OutlineInputBorder(border_radius=...) instead.",
            docs_reason="Use :attr:`border` with an "
            ":class:`~flet.OutlineInputBorder` instead.",
        ),
    ] = None
    """
    Rounds the corners of an outlined border.
    """

    border_width: Annotated[
        Optional[Number],
        V.deprecated(
            "border",
            version="1.0.0",
            delete_version="1.3.0",
            reason="Use border=OutlineInputBorder(side=BorderSide(width=...)) instead.",
            docs_reason="Use :attr:`border` with a :class:`~flet.BorderSide` instead.",
        ),
    ] = None
    """
    The width of the border in virtual pixels.
    """

    border_color: Annotated[
        Optional[ColorValue],
        V.deprecated(
            "border",
            version="1.0.0",
            delete_version="1.3.0",
            reason="Use border=OutlineInputBorder(side=BorderSide(color=...)) instead.",
            docs_reason="Use :attr:`border` with a :class:`~flet.BorderSide` instead.",
        ),
    ] = None
    """
    The border color.
    """

    focused_border_width: Annotated[
        Optional[Number],
        V.deprecated(
            "border",
            version="1.0.0",
            delete_version="1.3.0",
            reason="Use border={ControlState.FOCUSED: OutlineInputBorder(...)} "
            "instead.",
            docs_reason="Use :attr:`border` with a "
            ":attr:`flet.ControlState.FOCUSED` entry instead.",
        ),
    ] = None
    """
    Border width in focused state.
    """

    focused_border_color: Annotated[
        Optional[ColorValue],
        V.deprecated(
            "border",
            version="1.0.0",
            delete_version="1.3.0",
            reason="Use border={ControlState.FOCUSED: OutlineInputBorder(...)} "
            "instead.",
            docs_reason="Use :attr:`border` with a "
            ":attr:`flet.ControlState.FOCUSED` entry instead.",
        ),
    ] = None
    """
    Border color in focused state.
    """

    color: Optional[ColorValue] = None
    """
    Text color.
    """

    content_padding: Optional[PaddingValue] = None
    """
    The padding for the input decoration's container.

    With :attr:`height` set, only the left and right padding apply: the text is
    centered vertically in the field.
    """

    dense: bool = False
    """
    Whether the field uses less vertical space, as a dense
    :class:`~flet.TextField` does.

    It also makes the field's icons smaller. With :attr:`height` set, the
    height decides how tall the field is.
    """

    filled: bool = False
    """
    Whether the decoration's container is filled with theme :attr:`fill_color`.
    """

    fill_color: Optional[ColorValue] = None
    """
    Background color of the dropdown input text field.

    Note:
        Will not be visible if `filled=False`.
    """

    hover_color: Optional[ColorValue] = None
    """
    The color blended over the input field's fill color while the mouse hovers
    over it.

    Note:
        In Material 3, it's visible only when :attr:`filled` is `True`. In
        Material 2 (:attr:`flet.Theme.use_material3` set to `False`), it also
        tints the border of an unfilled field.
    """

    hint_text: Optional[str] = None
    """
    Text that suggests what sort of input the field accepts.

    Displayed on top of the input when it's empty and either (a) `label` is null or (b)
    the input has the focus.
    """

    hint_style: Optional[TextStyle] = None
    """
    The :class:`~flet.TextStyle` to use for :attr:`hint_text`.
    """

    helper_text: Optional[str] = None
    """
    Text that provides context about the input's value, such as how the value will be \
    used.

    If non-null, the text is displayed below the input decorator, in the same location
    as `error_text`. If a non-null `error_text` value is specified then the helper text
    is not shown.
    """

    helper_style: Optional[TextStyle] = None
    """
    The :class:`~flet.TextStyle` to use for :attr:`helper_text`.
    """

    text_input_action: Optional[TextInputAction] = None
    """
    The action button of the onscreen keyboard while the text input is
    :attr:`editable`.

    Every action also selects the highlighted option, if any, and closes the menu.

    If not set, :attr:`~flet.TextInputAction.DONE` is used.
    """

    def init(self):
        super().init()
        # The client sizes the field itself: `height` is the field's height,
        # with any helper or error text below it, and `width` is passed to the
        # menu, whose width follows the field's.
        self._internals["skip_properties"] = ["width", "height"]

    def __contains__(self, item):
        return item in self.options

    async def focus(self):
        """Requests focus for this control."""
        await self._invoke_method("focus")

    async def blur(self):
        """
        Removes focus from this control.

        On mobile, this also hides the on-screen keyboard.
        """
        await self._invoke_method("blur")
