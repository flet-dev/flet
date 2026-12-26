from dataclasses import field
from enum import Enum
from typing import Optional

from flet.controls.alignment import Alignment
from flet.controls.base_control import value
from flet.controls.border import BorderSide
from flet.controls.border_radius import BorderRadiusValue
from flet.controls.control_state import ControlStateValue
from flet.controls.duration import DurationValue
from flet.controls.padding import PaddingValue
from flet.controls.text_style import TextStyle
from flet.controls.types import (
    ColorValue,
    MouseCursor,
    Number,
    VisualDensity,
)

__all__ = [
    "BeveledRectangleBorder",
    "ButtonShapeVariant",
    "ButtonSizeVariant",
    "ButtonStyle",
    "ButtonVariant",
    "CircleBorder",
    "ContinuousRectangleBorder",
    "IconButtonWidthVariant",
    "MaterialShape",
    "MaterialShapeBorder",
    "OutlinedBorder",
    "RoundedRectangleBorder",
    "ShapeBorder",
    "StadiumBorder",
]


class ButtonVariant(Enum):
    """
    The color roles of the buttons in a :class:`~flet.ButtonGroup` or a \
    :class:`~flet.SplitButton`.
    """

    FILLED = "filled"
    """
    The most emphasis, like a :class:`~flet.FilledButton`.
    """

    TONAL = "tonal"
    """
    Less emphasis than :attr:`FILLED`, like a :class:`~flet.FilledTonalButton`.
    """

    OUTLINED = "outlined"
    """
    An outline and no background, like an :class:`~flet.OutlinedButton`.
    """

    ELEVATED = "elevated"
    """
    A shadow that separates the button from what's behind it, like a
    :class:`~flet.Button`.
    """


class ButtonSizeVariant(Enum):
    """
    The sizes of Material 3 Expressive buttons.
    """

    X_SMALL = "xSmall"
    """
    A height of `32`.
    """

    SMALL = "small"
    """
    A height of `40`, the default.
    """

    MEDIUM = "medium"
    """
    A height of `56`.
    """

    LARGE = "large"
    """
    A height of `96`.
    """

    X_LARGE = "xLarge"
    """
    A height of `136`.
    """


class ButtonShapeVariant(Enum):
    """
    The shapes of Material 3 Expressive buttons.
    """

    ROUND = "round"
    """
    Fully rounded ends, the default.
    """

    SQUARE = "square"
    """
    Slightly rounded corners.
    """


class IconButtonWidthVariant(Enum):
    """
    The widths of Material 3 Expressive icon buttons.
    """

    NARROW = "narrow"
    """
    Narrower than high.
    """

    STANDARD = "standard"
    """
    As wide as high, the default.
    """

    WIDE = "wide"
    """
    Wider than high.
    """


class MaterialShape(Enum):
    """
    The predefined shapes of Material 3 Expressive, for \
    :class:`~flet.MaterialShapeBorder`.
    """

    CIRCLE = "circle"
    """
    A circle.
    """

    SQUARE = "square"
    """
    A square with rounded corners.
    """

    SLANTED = "slanted"
    """
    A slanted square.
    """

    ARCH = "arch"
    """
    An arch.
    """

    SEMI_CIRCLE = "semiCircle"
    """
    A half circle.
    """

    OVAL = "oval"
    """
    A tilted oval.
    """

    PILL = "pill"
    """
    A tilted pill.
    """

    TRIANGLE = "triangle"
    """
    A rounded triangle.
    """

    ARROW = "arrow"
    """
    An arrow head.
    """

    FAN = "fan"
    """
    A fan.
    """

    DIAMOND = "diamond"
    """
    A diamond.
    """

    CLAM_SHELL = "clamShell"
    """
    A clam shell.
    """

    PENTAGON = "pentagon"
    """
    A rounded pentagon.
    """

    GEM = "gem"
    """
    A gem.
    """

    SUNNY = "sunny"
    """
    A sun with 8 short rays.
    """

    VERY_SUNNY = "verySunny"
    """
    A sun with 8 longer rays.
    """

    COOKIE_4_SIDED = "cookie4Sided"
    """
    A cookie with 4 sides.
    """

    COOKIE_6_SIDED = "cookie6Sided"
    """
    A cookie with 6 sides.
    """

    COOKIE_7_SIDED = "cookie7Sided"
    """
    A cookie with 7 sides.
    """

    COOKIE_9_SIDED = "cookie9Sided"
    """
    A cookie with 9 sides.
    """

    COOKIE_12_SIDED = "cookie12Sided"
    """
    A cookie with 12 sides.
    """

    CLOVER_4_LEAF = "clover4Leaf"
    """
    A clover with 4 leaves.
    """

    CLOVER_8_LEAF = "clover8Leaf"
    """
    A clover with 8 leaves.
    """

    BURST = "burst"
    """
    A burst with 12 sharp points.
    """

    SOFT_BURST = "softBurst"
    """
    A burst with 10 soft points.
    """

    BOOM = "boom"
    """
    A burst with 15 long, sharp points.
    """

    SOFT_BOOM = "softBoom"
    """
    A burst with 16 long, soft points.
    """

    FLOWER = "flower"
    """
    A flower with 8 petals.
    """

    PUFFY = "puffy"
    """
    A wide cloud.
    """

    PUFFY_DIAMOND = "puffyDiamond"
    """
    A cloud in the shape of a diamond.
    """

    GHOSTISH = "ghostish"
    """
    A ghost.
    """

    PIXEL_CIRCLE = "pixelCircle"
    """
    A circle made of pixels.
    """

    PIXEL_TRIANGLE = "pixelTriangle"
    """
    A triangle made of pixels.
    """

    BUN = "bun"
    """
    A bun.
    """

    HEART = "heart"
    """
    A heart.
    """


@value
class ShapeBorder:
    """
    Base class for shape outlines. Not intended to be used directly.

    See subclasses/implementations:

    - :class:`~flet.OutlinedBorder`
    """


@value
class OutlinedBorder(ShapeBorder):
    """
    An abstract class that can be used to create custom borders.

    See subclasses/implementations:

    - :class:`~flet.BeveledRectangleBorder`
    - :class:`~flet.ContinuousRectangleBorder`
    - :class:`~flet.CircleBorder`
    - :class:`~flet.MaterialShapeBorder`
    - :class:`~flet.RoundedRectangleBorder`
    - :class:`~flet.StadiumBorder`
    """

    side: Optional[BorderSide] = None
    """
    The border outline's color and weight.
    """

    _type: Optional[str] = field(init=False, repr=False, compare=False, default=None)


@value
class StadiumBorder(OutlinedBorder):
    """
    A border that looks like a stadium.
    """

    def __post_init__(self):
        self._type = "stadium"

    def copy(
        self,
        *,
        side: Optional[BorderSide] = None,
    ) -> "StadiumBorder":
        """
        Returns a copy of this object with the specified properties overridden.
        """
        return StadiumBorder(
            side=side if side is not None else self.side,
        )


@value
class RoundedRectangleBorder(OutlinedBorder):
    """
    A border with rounded rectangle corners.
    """

    radius: BorderRadiusValue = 0
    """
    The radius for each corner.
    """

    def __post_init__(self):
        self._type = "roundedRectangle"

    def copy(
        self,
        *,
        side: Optional[BorderSide] = None,
        radius: Optional[BorderRadiusValue] = None,
    ) -> "RoundedRectangleBorder":
        """
        Returns a copy of this object with the specified properties overridden.
        """
        return RoundedRectangleBorder(
            side=side if side is not None else self.side,
            radius=radius if radius is not None else self.radius,
        )


@value
class CircleBorder(OutlinedBorder):
    """
    A border with a circle shape.
    """

    eccentricity: Number = 0.0
    """
    Defines how much the circle deforms to fit a rectangle.

    `0.0` keeps the shape circular, touching at least two sides of the rectangle.
    `1.0` fully deforms it into an oval touching all sides.
    """

    def __post_init__(self):
        self._type = "circle"

    def copy(
        self,
        *,
        side: Optional[BorderSide] = None,
        eccentricity: Optional[Number] = None,
    ) -> "CircleBorder":
        """
        Returns a copy of this object with the specified properties overridden.
        """
        return CircleBorder(
            side=side if side is not None else self.side,
            eccentricity=eccentricity
            if eccentricity is not None
            else self.eccentricity,
        )


@value
class BeveledRectangleBorder(RoundedRectangleBorder):
    """
    A border with beveled rectangle corners.
    """

    def __post_init__(self):
        self._type = "beveledRectangle"

    def copy(
        self,
        *,
        side: Optional[BorderSide] = None,
        radius: Optional[BorderRadiusValue] = None,
    ) -> "BeveledRectangleBorder":
        """
        Returns a copy of this object with the specified properties overridden.
        """
        return BeveledRectangleBorder(
            side=side if side is not None else self.side,
            radius=radius if radius is not None else self.radius,
        )


@value
class ContinuousRectangleBorder(RoundedRectangleBorder):
    """
    A border with continuous rectangle corners.
    """

    def __post_init__(self):
        self._type = "continuousRectangle"

    def copy(
        self,
        *,
        side: Optional[BorderSide] = None,
        radius: Optional[BorderRadiusValue] = None,
    ) -> "ContinuousRectangleBorder":
        """
        Returns a copy of this object with the specified properties overridden.
        """
        return ContinuousRectangleBorder(
            side=side if side is not None else self.side,
            radius=radius if radius is not None else self.radius,
        )


@value
class MaterialShapeBorder(OutlinedBorder):
    """
    A border with one of the predefined shapes of Material 3 Expressive.

    The shape keeps its proportions, so it's centered in a control that isn't square.
    A control that animates its shape, such as a button with a different shape for each
    :class:`~flet.ControlState`, morphs one into the other.

    ```python
    ft.Card(
        shape=ft.MaterialShapeBorder(shape=ft.MaterialShape.COOKIE_9_SIDED),
        content=ft.Container(width=100, height=100),
    )
    ```
    """

    shape: MaterialShape = MaterialShape.CIRCLE
    """
    The shape to draw.
    """

    def __post_init__(self):
        self._type = "material"

    def copy(
        self,
        *,
        side: Optional[BorderSide] = None,
        shape: Optional[MaterialShape] = None,
    ) -> "MaterialShapeBorder":
        """
        Returns a copy of this object with the specified properties overridden.
        """
        return MaterialShapeBorder(
            side=side if side is not None else self.side,
            shape=shape if shape is not None else self.shape,
        )


@value
class ButtonStyle:
    """
    Allows controlling all visual aspects of a button, such as shape, foreground, \
    background and shadow colors, content padding, border width and radius.

    Most of these style attributes could be configured for all or particular
    :class:`~flet.ControlState` of a button,
    such as `HOVERED`, `FOCUSED`, `DISABLED` and others.
    """

    color: Optional[ControlStateValue[ColorValue]] = None
    """
    The color for the button's Text and Icon control descendants.
    """

    bgcolor: Optional[ControlStateValue[ColorValue]] = None
    """
    The button's background fill color.
    """

    overlay_color: Optional[ControlStateValue[ColorValue]] = None
    """
    The highlight color that's typically used to indicate that the button is focused, \
    hovered, or pressed.
    """

    shadow_color: Optional[ControlStateValue[ColorValue]] = None
    """
    The shadow color of the button's Material.
    """

    elevation: Optional[ControlStateValue[Optional[Number]]] = None
    """
    The elevation of the button's Material.
    """

    animation_duration: Optional[DurationValue] = None
    """
    Defines the duration in milliseconds of animated changes for shape and elevation.
    """

    padding: Optional[ControlStateValue[PaddingValue]] = None
    """
    The padding between the button's boundary and its content.
    """

    side: Optional[ControlStateValue[BorderSide]] = None
    """
    Defines the button's border outline.
    """

    shape: Optional[ControlStateValue[OutlinedBorder]] = None
    """
    The shape of the button's underlying Material.
    """

    alignment: Optional[Alignment] = None
    """
    The alignment of the button's content.
    """

    enable_feedback: Optional[bool] = None
    """
    Whether detected gestures should provide acoustic and/or haptic feedback.
    """

    text_style: Optional[ControlStateValue[TextStyle]] = None
    """
    The text style of the button's `Text` control descendants.
    """

    icon_size: Optional[ControlStateValue[Optional[Number]]] = None
    """
    The icon's size inside of the button.
    """

    icon_color: Optional[ControlStateValue[ColorValue]] = None
    """
    The icon's color inside the button.

    If not set or `None`, then the `color` will be used.
    """

    visual_density: Optional[VisualDensity] = None
    """
    Defines how compact the button's layout will be.
    """

    mouse_cursor: Optional[ControlStateValue[MouseCursor]] = None
    """
    The cursor to be displayed when the mouse pointer enters or is hovering over the \
    button.
    """

    size_variant: Optional[ButtonSizeVariant] = None
    """
    The size of the button.

    Defaults to :attr:`flet.ButtonSizeVariant.SMALL`.

    Note:
        Has effect only when :attr:`flet.Theme.style_variant` is
        :attr:`flet.StyleVariant.MATERIAL3_EXPRESSIVE`.
    """

    shape_variant: Optional[ButtonShapeVariant] = None
    """
    The shape of the button, which changes while it's pressed or selected.

    Defaults to :attr:`flet.ButtonShapeVariant.ROUND`. :attr:`shape` overrides it.

    Note:
        Has effect only when :attr:`flet.Theme.style_variant` is
        :attr:`flet.StyleVariant.MATERIAL3_EXPRESSIVE`.
    """

    icon_button_width: Optional[IconButtonWidthVariant] = None
    """
    The width of an :class:`~flet.IconButton`.

    Defaults to :attr:`flet.IconButtonWidthVariant.STANDARD`.

    Note:
        Has effect only when :attr:`flet.Theme.style_variant` is
        :attr:`flet.StyleVariant.MATERIAL3_EXPRESSIVE`.
    """

    def copy(
        self,
        *,
        color: Optional[ControlStateValue[ColorValue]] = None,
        bgcolor: Optional[ControlStateValue[ColorValue]] = None,
        overlay_color: Optional[ControlStateValue[ColorValue]] = None,
        shadow_color: Optional[ControlStateValue[ColorValue]] = None,
        elevation: Optional[ControlStateValue[Optional[Number]]] = None,
        animation_duration: Optional[DurationValue] = None,
        padding: Optional[ControlStateValue[PaddingValue]] = None,
        side: Optional[ControlStateValue[BorderSide]] = None,
        shape: Optional[ControlStateValue[OutlinedBorder]] = None,
        alignment: Optional[Alignment] = None,
        enable_feedback: Optional[bool] = None,
        text_style: Optional[ControlStateValue[TextStyle]] = None,
        icon_size: Optional[ControlStateValue[Optional[Number]]] = None,
        icon_color: Optional[ControlStateValue[ColorValue]] = None,
        visual_density: Optional[VisualDensity] = None,
        mouse_cursor: Optional[ControlStateValue[MouseCursor]] = None,
        size_variant: Optional[ButtonSizeVariant] = None,
        shape_variant: Optional[ButtonShapeVariant] = None,
        icon_button_width: Optional[IconButtonWidthVariant] = None,
    ) -> "ButtonStyle":
        """
        Returns a copy of this object with the specified properties overridden.
        """
        return ButtonStyle(
            color=color if color is not None else self.color,
            bgcolor=bgcolor if bgcolor is not None else self.bgcolor,
            overlay_color=overlay_color
            if overlay_color is not None
            else self.overlay_color,
            shadow_color=shadow_color
            if shadow_color is not None
            else self.shadow_color,
            elevation=elevation if elevation is not None else self.elevation,
            animation_duration=animation_duration
            if animation_duration is not None
            else self.animation_duration,
            padding=padding if padding is not None else self.padding,
            side=side if side is not None else self.side,
            shape=shape if shape is not None else self.shape,
            alignment=alignment if alignment is not None else self.alignment,
            enable_feedback=enable_feedback
            if enable_feedback is not None
            else self.enable_feedback,
            text_style=text_style if text_style is not None else self.text_style,
            icon_size=icon_size if icon_size is not None else self.icon_size,
            icon_color=icon_color if icon_color is not None else self.icon_color,
            visual_density=visual_density
            if visual_density is not None
            else self.visual_density,
            mouse_cursor=mouse_cursor
            if mouse_cursor is not None
            else self.mouse_cursor,
            size_variant=size_variant
            if size_variant is not None
            else self.size_variant,
            shape_variant=shape_variant
            if shape_variant is not None
            else self.shape_variant,
            icon_button_width=icon_button_width
            if icon_button_width is not None
            else self.icon_button_width,
        )
