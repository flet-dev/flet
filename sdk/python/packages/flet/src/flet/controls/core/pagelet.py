from dataclasses import field
from typing import Annotated, Optional, Union

from flet.controls.adaptive_control import AdaptiveControl
from flet.controls.base_control import control
from flet.controls.control import Control
from flet.controls.cupertino.cupertino_app_bar import CupertinoAppBar
from flet.controls.cupertino.cupertino_navigation_bar import CupertinoNavigationBar
from flet.controls.layout_control import LayoutControl
from flet.controls.material.app_bar import AppBar
from flet.controls.material.bottom_app_bar import BottomAppBar
from flet.controls.material.navigation_bar import NavigationBar
from flet.controls.material.navigation_drawer import NavigationDrawer
from flet.controls.transform import OffsetValue
from flet.controls.types import ColorValue, FloatingActionButtonLocation
from flet.utils.validation import V

__all__ = ["Pagelet"]


@control("Pagelet")
class Pagelet(LayoutControl, AdaptiveControl):
    """
    Implements the basic Material Design visual layout structure.

    Use it for projects that require a "page within a page" layouts with its own
    :class:`~flet.AppBar`, :class:`~flet.BottomAppBar`, :class:`~flet.NavigationDrawer`,
    such as demos and galleries.
    """

    content: Annotated[
        Control,
        V.visible_control(),
    ]
    """
    A child Control contained by this Pagelet.

    The control in the content of the Pagelet is positioned at the top-left of the
    available space between the app bar and the bottom of the Pagelet.

    Raises:
        ValueError: If it is not visible.
    """

    appbar: Optional[Union[AppBar, CupertinoAppBar]] = None
    """
    An :class:`~flet.AppBar` control to display at the top of the Pagelet.
    """

    navigation_bar: Optional[Union[NavigationBar, CupertinoNavigationBar]] = None
    """
    A navigation bar (:class:`~flet.NavigationBar` or \
    :class:`~flet.CupertinoNavigationBar`) control to display at the bottom of the \
    `Pagelet`.

    Note:
        If both the `navigation_bar` and :attr:`bottom_appbar`
        properties are specified, `navigation_bar` takes precedence and will
        be displayed.
    """

    bottom_appbar: Optional[BottomAppBar] = None
    """
    A :class:`~flet.BottomAppBar` control to display at the bottom of this Pagelet.

    Note:
        If both the `bottom_appbar` and :attr:`navigation_bar`
        properties are specified, `navigation_bar` takes precedence and will
        be displayed.
    """

    extend_body_behind_appbar: bool = field(default=False, kw_only=True)
    """
    Whether the :attr:`appbar` overlays the :attr:`content`.

    If `True`, the content extends up behind the app bar: it starts at the top of
    this Pagelet and the app bar is drawn over it, so the content shows through an
    app bar whose `bgcolor` is translucent. If `False`, the content starts below
    the app bar.

    The app bar overlays whatever is at the top of the content. A vertically
    scrolling :class:`~flet.ListView` or :class:`~flet.GridView` without its own
    `padding` is padded by the app bar's height, so its first item starts below
    the app bar and the items scroll behind it. To keep other content clear of the
    app bar, such as a horizontal list, wrap it in a :class:`~flet.SafeArea`.

    Note:
        Has no effect on a :class:`~flet.CupertinoAppBar` (or on an
        :class:`~flet.AppBar` that this Pagelet shows as one when
        :attr:`~flet.AdaptiveControl.adaptive` is set on iOS and macOS). Those
        overlay the content whenever their `bgcolor` is translucent, such as
        `ft.Colors.with_opacity(0.8, ft.Colors.WHITE)`, but they show that color
        only once content scrolls under them, and the Pagelet's background
        before. To see the content through them right away, set
        :attr:`~flet.CupertinoAppBar.automatic_background_visibility` to `False`;
        :attr:`~flet.CupertinoAppBar.enable_background_filter_blur` blurs what
        shows through. To keep the content below a translucent one, wrap it in a
        :class:`~flet.SafeArea`.
    """

    extend_body_behind_bottom_bar: bool = field(default=False, kw_only=True)
    """
    Whether the :attr:`navigation_bar` or :attr:`bottom_appbar` overlays the
    :attr:`content`.

    If `True`, the content extends down behind the bar: it ends at the bottom of
    this Pagelet and the bar is drawn over it, so the content shows through a bar
    whose `bgcolor` is translucent, or around the notch that a
    :class:`~flet.BottomAppBar` cuts for the :attr:`floating_action_button`. If
    `False`, the content ends above the bar.

    The bar overlays whatever is at the bottom of the content. A vertically
    scrolling :class:`~flet.ListView` or :class:`~flet.GridView` without its own
    `padding` is padded by the bar's height, so the items scroll behind the bar
    but the last one stops above it. To keep other content clear of the bar, such
    as a horizontal list, wrap it in a :class:`~flet.SafeArea`.
    """

    resize_to_avoid_bottom_inset: Optional[bool] = None
    """
    Whether the body of this Pagelet should resize to avoid the on-screen keyboard.

    If `True`, the content is resized when the keyboard appears,
    so it is pushed upward. If `False`, the Pagelet does not resize and the keyboard
    overlays the content (floats on top of it).

    When `None`, the default behavior of the underlying `Scaffold` is used
    (`True`).

    Note:
        Only affects the on-screen keyboard on mobile platforms.
    """

    bottom_sheet: Optional[Control] = None
    """
    The persistent bottom sheet to show information that supplements the primary \
    content of this Pagelet.
    """

    drawer: Optional[NavigationDrawer] = None
    """
    A :class:`~flet.NavigationDrawer` control to display as a panel sliding from the \
    start edge of the page.
    """

    end_drawer: Optional[NavigationDrawer] = None
    """
    A :class:`~flet.NavigationDrawer` control to display as a panel sliding from the \
    end edge of the page.
    """

    floating_action_button: Optional[Control] = None
    """
    A :class:`~flet.FloatingActionButton`
    control to display on top of this Pagelet's content.
    """

    floating_action_button_location: Optional[
        Union[FloatingActionButtonLocation, OffsetValue]
    ] = FloatingActionButtonLocation.END_FLOAT
    """
    Defines the position of the :attr:`floating_action_button`.
    """

    bgcolor: Optional[ColorValue] = None
    """
    Background color of this Pagelet.
    """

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
