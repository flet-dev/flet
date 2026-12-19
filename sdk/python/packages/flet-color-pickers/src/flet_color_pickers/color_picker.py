from enum import Enum
from typing import Annotated, Optional

import flet as ft

__all__ = ["ColorLabelType", "ColorPicker", "HsvColor", "PaletteType"]


class ColorLabelType(Enum):
    """Defines which textual color representations are shown by the picker."""

    HEX = "hex"
    """Hexadecimal notation (for example `#RRGGBB`)."""

    RGB = "rgb"
    """Red, green, blue channel notation."""

    HSV = "hsv"
    """Hue, saturation, value notation."""

    HSL = "hsl"
    """Hue, saturation, lightness notation."""


class PaletteType(Enum):
    """
    Defines the interactive palette layout used by \
    :class:`~flet_color_pickers.ColorPicker`.

    Each value selects which color channels are controlled by the 2D palette and
    which channel is moved to a separate slider.
    """

    HSV = "hsv"
    """HSV palette area with default channel arrangement."""

    HSV_WITH_HUE = "hsvWithHue"
    """HSV palette where hue is controlled in the palette interaction."""

    HSV_WITH_VALUE = "hsvWithValue"
    """HSV palette where value/brightness is controlled in the palette interaction."""

    HSV_WITH_SATURATION = "hsvWithSaturation"
    """HSV palette where saturation is controlled in the palette interaction."""

    HSL = "hsl"
    """HSL palette area with default channel arrangement."""

    HSL_WITH_HUE = "hslWithHue"
    """HSL palette where hue is controlled in the palette interaction."""

    HSL_WITH_LIGHTNESS = "hslWithLightness"
    """HSL palette where lightness is controlled in the palette interaction."""

    HSL_WITH_SATURATION = "hslWithSaturation"
    """HSL palette where saturation is controlled in the palette interaction."""

    RGB_WITH_BLUE = "rgbWithBlue"
    """RGB palette with blue as the varying channel."""

    RGB_WITH_GREEN = "rgbWithGreen"
    """RGB palette with green as the varying channel."""

    RGB_WITH_RED = "rgbWithRed"
    """RGB palette with red as the varying channel."""

    HUE_WHEEL = "hueWheel"
    """Circular hue wheel palette."""


@ft.value
class HsvColor:
    """Represents a color in the HSV color space with alpha channel."""

    alpha: ft.Number
    """Opacity component in range `0.0..1.0`."""

    hue: ft.Number
    """Hue angle component in degrees."""

    saturation: ft.Number
    """Saturation component in range `0.0..1.0`."""

    value: ft.Number
    """Value/brightness component in range `0.0..1.0`."""


@ft.control("ColorPicker")
class ColorPicker(ft.LayoutControl):
    """
    A full-featured color picker with palette, sliders, labels, and optional
    history.
    """

    color: Annotated[Optional[ft.ColorValue], ft.ClientPolicy.WRITABLE] = None
    """
    The currently selected color.
    """

    color_picker_width: Optional[ft.Number] = None
    """
    Width of the color picker in virtual pixels.
    """

    color_history: Annotated[
        Optional[list[ft.ColorValue]], ft.ClientPolicy.WRITABLE
    ] = None
    """
    A list of colors to display as a history palette.

    To be notified when the palette changes, set `on_history_change`.
    """

    display_thumb_color: bool = True
    """
    Whether to display the thumb color in slider.
    """

    enable_alpha: bool = True
    """
    Whether to enable alpha (opacity) slider.
    """

    hex_input_bar: bool = True
    """
    Whether to show the hex input bar.
    """

    label_text_style: Optional[ft.TextStyle] = None
    """
    Text style for labels.
    """

    label_types: Optional[list[ColorLabelType]] = None
    """
    Color label types to display.
    """

    palette_type: Optional[PaletteType] = None
    """
    Palette type for the picker area.
    """

    picker_area_border_radius: Optional[ft.BorderRadiusValue] = None
    """
    Border radius for the picker area.
    """

    picker_area_height_percent: Optional[ft.Number] = None
    """
    Height of the picker area as a percentage of the picker width.
    """

    hsv_color: Annotated[Optional[HsvColor], ft.ClientPolicy.WRITABLE] = None
    """
    The currently selected HSV color.

    Provide an `HsvColor` instance with fields: `alpha`, `hue`, `saturation`,
    `value`.
    """

    on_color_change: Optional[ft.ControlEventHandler["ColorPicker"]] = None
    """
    Called when the picker color is changed.

    The :attr:`~flet.Event.data` property of the event handler argument contains
    the color value as a hex string.
    """

    on_history_change: Optional[ft.ControlEventHandler["ColorPicker"]] = None
    """
    Called when the history palette is changed.

    The :attr:`~flet.Event.data` property of the event handler argument contains
    the list of color values as hex strings.
    """

    on_hsv_color_change: Optional[ft.ControlEventHandler["ColorPicker"]] = None
    """
    Called when the picker HSV color is changed.

    The :attr:`~flet.Event.data` property of the event handler argument contains
    the HSV values as a dict with keys: `alpha`, `hue`, `saturation`, `value`.
    """
