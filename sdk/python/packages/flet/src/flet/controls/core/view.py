from dataclasses import field
from typing import TYPE_CHECKING, Annotated, Optional, Union

from flet.controls.alignment import Alignment
from flet.controls.animation import AnimationValue
from flet.controls.base_control import BaseControl, control
from flet.controls.box import BoxDecoration
from flet.controls.control import Control
from flet.controls.control_event import ControlEventHandler, EventHandler
from flet.controls.layout_control import LayoutSizeChangeEvent
from flet.controls.margin import MarginValue
from flet.controls.material.app_bar import AppBar
from flet.controls.material.bottom_app_bar import BottomAppBar
from flet.controls.material.floating_action_button import FloatingActionButton
from flet.controls.material.navigation_bar import NavigationBar
from flet.controls.material.navigation_drawer import NavigationDrawer
from flet.controls.padding import Padding, PaddingValue
from flet.controls.scrollable_control import ScrollableControl
from flet.controls.services.service import Service
from flet.controls.transform import (
    Flip,
    OffsetValue,
    RotateValue,
    ScaleValue,
    Transform,
)
from flet.controls.types import (
    ColorValue,
    CrossAxisAlignment,
    FloatingActionButtonLocation,
    MainAxisAlignment,
    Number,
)
from flet.utils.validation import V

if TYPE_CHECKING:
    # Annotation-only (quoted below): deferred so a View doesn't eagerly pull the
    # Cupertino controls (cold-start import cost).
    from flet.controls.cupertino.cupertino_app_bar import CupertinoAppBar
    from flet.controls.cupertino.cupertino_navigation_bar import (
        CupertinoNavigationBar,
    )

__all__ = ["View"]


@control("View")
class View(ScrollableControl):
    """
    View is the top most container for all other controls.

    A root view is automatically created when a new user session started.
    From layout perspective the View represents a :class:`~flet.Column`
    control, so it has a similar behavior and shares same properties.
    """

    controls: list[BaseControl] = field(default_factory=list)
    """
    A list of controls to display.
    """

    route: str = field(default_factory=lambda: "/")
    """
    View's route - not currently used by Flet framework, but can be used in a user \
    program to update :attr:`flet.Page.route` when a view popped.
    """

    appbar: "Optional[Union[AppBar, CupertinoAppBar]]" = None
    """
    An :class:`~flet.AppBar` control to display at the top of the `Page`.
    """

    bottom_appbar: Optional[BottomAppBar] = None
    """
    A :class:`~flet.BottomAppBar` control to display at the bottom of the `Page`.
    """

    floating_action_button: Optional[FloatingActionButton] = None
    """
    A :class:`~flet.FloatingActionButton` control to display on top of `Page` content.
    """

    floating_action_button_location: Optional[
        Union[FloatingActionButtonLocation, OffsetValue]
    ] = None
    """
    Describes position of :attr:`floating_action_button`
    """

    navigation_bar: "Union[NavigationBar, CupertinoNavigationBar, None]" = None
    """
    A navigation bar (:class:`~flet.NavigationBar` or \
    :class:`~flet.CupertinoNavigationBar`) control to display at the bottom of the \
    `Page`.
    """

    extend_body_behind_appbar: bool = field(default=False, kw_only=True)
    """
    Whether the :attr:`appbar` overlays the body.

    If `True`, the body extends up behind the app bar: it starts at the top of the
    view and the app bar is drawn over it, so the body shows through an app bar
    whose `bgcolor` is translucent. If `False`, the body starts below the app bar.

    The app bar overlays whatever is at the top of the body. A vertically
    scrolling :class:`~flet.ListView` or :class:`~flet.GridView` without its own
    `padding` is padded by the app bar's height, so its first item starts below
    the app bar and the items scroll behind it. To keep other content clear of the
    app bar, such as a horizontal list, wrap it in a :class:`~flet.SafeArea`.

    Note:
        Has no effect on a :class:`~flet.CupertinoAppBar`, or on an
        :class:`~flet.AppBar` that a page with
        :attr:`~flet.AdaptiveControl.adaptive` set shows as one on iOS and macOS.
        Those overlay the body whenever their `bgcolor` is translucent, such as
        `ft.Colors.with_opacity(0.8, ft.Colors.WHITE)`, but they show that color
        only once content scrolls under them, and the page background before.
        To see the body through them right away, set
        :attr:`~flet.CupertinoAppBar.automatic_background_visibility` to `False`;
        :attr:`~flet.CupertinoAppBar.enable_background_filter_blur` blurs what
        shows through. To keep the body below a translucent one, wrap it in a
        :class:`~flet.SafeArea`.
    """

    extend_body_behind_bottom_bar: bool = field(default=False, kw_only=True)
    """
    Whether the :attr:`navigation_bar` or :attr:`bottom_appbar` overlays the body.

    If `True`, the body extends down behind the bar: it ends at the bottom of the
    view and the bar is drawn over it, so the body shows through a bar whose
    `bgcolor` is translucent, or around the notch that a
    :class:`~flet.BottomAppBar` cuts for the :attr:`floating_action_button`. If
    `False`, the body ends above the bar.

    The bar overlays whatever is at the bottom of the body. A vertically
    scrolling :class:`~flet.ListView` or :class:`~flet.GridView` without its own
    `padding` is padded by the bar's height, so the items scroll behind the bar
    but the last one stops above it. To keep other content clear of the bar, such
    as a horizontal list, wrap it in a :class:`~flet.SafeArea`.
    """

    resize_to_avoid_bottom_inset: Optional[bool] = None
    """
    Whether the body of this View should resize to avoid the on-screen keyboard.

    If `True`, the content is resized when the keyboard appears,
    so it is pushed upward. If `False`, the View does not resize and the keyboard
    overlays the content (floats on top of it).

    When `None`, the default behavior of the underlying `Scaffold` is used
    (`True`).

    Note:
        Only affects the on-screen keyboard on mobile platforms.
    """

    drawer: Optional[NavigationDrawer] = None
    """
    A :class:`~flet.NavigationDrawer` control to display as a panel sliding from the \
    start edge of the view.
    """

    end_drawer: Optional[NavigationDrawer] = None
    """
    A :class:`~flet.NavigationDrawer` control to display as a panel sliding from the \
    end edge of the view.
    """

    vertical_alignment: MainAxisAlignment = MainAxisAlignment.START
    """
    Defines how the child :attr:`controls` should be placed vertically.
    """

    horizontal_alignment: CrossAxisAlignment = CrossAxisAlignment.START
    """
    How the child Controls should be placed horizontally.
    """

    spacing: Number = 10
    """
    The vertical spacing between :attr:`controls` on the `Page`.

    Note:
        Has effect only when :attr:`vertical_alignment`
        is set to :attr:`flet.MainAxisAlignment.START`,
        :attr:`flet.MainAxisAlignment.END`, or :attr:`flet.MainAxisAlignment.CENTER`.
    """

    padding: Optional[PaddingValue] = field(default_factory=lambda: Padding.all(10))
    """
    A space between page contents and its edges.
    """

    bgcolor: Optional[ColorValue] = None
    """
    Background color of the view.
    """

    decoration: Optional[BoxDecoration] = None
    """
    The background decoration.
    """

    foreground_decoration: Optional[BoxDecoration] = None
    """
    The foreground decoration.
    """

    fullscreen_dialog: bool = False
    """
    If `True`, the view is a fullscreen modal dialog.
    """

    services: list[Service] = field(default_factory=list, metadata={"skip": True})
    """
    A list of :class:`~flet.Service` controls associated with this view.
    """

    can_pop: bool = True
    """
    Whether the view can be popped.
    """

    on_confirm_pop: Optional[ControlEventHandler["View"]] = None
    """
    An event handler that is called when the view is about to be popped.
    You can use this event to confirm or cancel the pop action by calling
    :meth:`confirm_pop` method.
    """

    size_change_interval: int = 10
    """
    Sampling interval in milliseconds for :attr:`on_size_change` event.

    Setting to `0` calls :attr:`on_size_change` immediately on every change.
    """

    on_size_change: Optional[EventHandler[LayoutSizeChangeEvent["View"]]] = None
    """
    Called when the size of this view's body changes.

    The body is the area between the app bar and the bottom navigation bar or
    bottom app bar, including :attr:`padding`; it also covers a bar it extends
    behind (see :attr:`extend_body_behind_appbar` and
    :attr:`extend_body_behind_bottom_bar`). It shrinks while the on-screen
    keyboard is shown. For the size of the whole window, use
    :attr:`flet.Page.on_resize`.

    :attr:`size_change_interval` defines how often this event is called.
    """

    width: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    height: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    min_width: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    max_width: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    min_height: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    max_height: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    left: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    top: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    right: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    bottom: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    align: Annotated[
        Optional[Alignment],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    margin: Annotated[
        Optional[MarginValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    rotate: Annotated[
        Optional[RotateValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    scale: Annotated[
        Optional[ScaleValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    offset: Annotated[
        Optional[OffsetValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    flip: Annotated[
        Optional[Flip],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    transform: Annotated[
        Optional[Transform],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    aspect_ratio: Annotated[
        Optional[Number],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_opacity: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_size: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_position: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_align: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_margin: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_rotation: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_scale: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    animate_offset: Annotated[
        Optional[AnimationValue],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    on_animation_end: Annotated[
        Optional[ControlEventHandler["View"]],
        V.deprecated(
            version="1.2.0",
            delete_version="1.5.0",
            reason="A View always fills its page, so this property has no effect.",
        ),
    ] = None
    """
    Has no effect.
    """

    def init(self):
        super().init()
        self._internals["host_expanded"] = True

    # Magic methods
    def __contains__(self, item: Control) -> bool:
        return item in self.controls

    async def confirm_pop(self, should_pop: bool) -> None:
        """
        Resolves a pending pop-confirmation request for this view.

        Call this from :attr:`on_confirm_pop` to allow or cancel the current
        back-navigation attempt.

        Args:
            should_pop: `True` to proceed with popping this view, `False` to
                keep the view on the navigation stack.

        Notes:
            - This method only has effect while a pop confirmation is pending.
            - If not called, the frontend confirmation wait times out and the
                pop is canceled.
        """
        await self._invoke_method("confirm_pop", {"should_pop": should_pop})

    async def show_drawer(self):
        """
        Show the drawer.

        Raises:
            ValueError: If no :attr:`drawer` is defined.
        """
        if self.drawer is None:
            raise ValueError("No drawer defined")
        await self._invoke_method("show_drawer")

    async def close_drawer(self):
        """
        Close the drawer.
        """
        await self._invoke_method("close_drawer")

    async def show_end_drawer(self):
        """
        Show the end drawer.

        Raises:
            ValueError: If no :attr:`end_drawer` is defined.
        """
        if self.end_drawer is None:
            raise ValueError("No end_drawer defined")
        await self._invoke_method("show_end_drawer")

    async def close_end_drawer(self):
        """
        Close the end drawer.
        """
        await self._invoke_method("close_end_drawer")
