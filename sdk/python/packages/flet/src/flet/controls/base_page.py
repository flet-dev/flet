import logging
import weakref
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import (
    TYPE_CHECKING,
    Annotated,
    Optional,
    Union,
)

from flet.components.public_utils import unwrap_component
from flet.controls.adaptive_control import AdaptiveControl
from flet.controls.animation import AnimationCurve, AnimationStyle
from flet.controls.base_control import BaseControl, ClientPolicy, control
from flet.controls.box import BoxDecoration
from flet.controls.context import context
from flet.controls.control import Control
from flet.controls.control_event import (
    ControlEvent,
    Event,
    EventHandler,
)
from flet.controls.core.view import View
from flet.controls.dialog_control import DialogControl
from flet.controls.duration import DurationValue
from flet.controls.geometry import Size
from flet.controls.keys import ScrollKey
from flet.controls.material.app_bar import AppBar
from flet.controls.material.bottom_app_bar import BottomAppBar
from flet.controls.material.floating_action_button import FloatingActionButton
from flet.controls.material.navigation_bar import NavigationBar
from flet.controls.material.navigation_drawer import NavigationDrawer
from flet.controls.padding import Padding, PaddingValue
from flet.controls.scrollable_control import DragStartBehavior, Scrollbar, ScrollPhysics
from flet.controls.services.service import Service
from flet.controls.transform import OffsetValue
from flet.controls.types import (
    ColorValue,
    CrossAxisAlignment,
    FloatingActionButtonLocation,
    LocaleConfiguration,
    MainAxisAlignment,
    Number,
    Orientation,
    PointerDeviceType,
    ScrollMode,
    ThemeMode,
)

logger = logging.getLogger("flet")

_MANAGED_DIALOG_DISMISS_ORIGINAL = "_managed_dialog_dismiss_original"
_MANAGED_DIALOG_DISMISS_WRAPPER = "_managed_dialog_dismiss_wrapper"

if TYPE_CHECKING:
    # Annotation-only (quoted at use sites): deferred so a Page doesn't eagerly
    # pull the Cupertino controls (cold-start import cost).
    from flet.controls.cupertino.cupertino_app_bar import CupertinoAppBar
    from flet.controls.cupertino.cupertino_navigation_bar import (
        CupertinoNavigationBar,
    )
    from flet.controls.theme import Theme


@dataclass
class PageMediaData:
    """
    Represents the environmental metrics of a page or window.

    This data is updated whenever the platform window or layout changes,
    such as when rotating a device, resizing a browser window, or adjusting
    system UI elements like the keyboard or safe areas.
    """

    padding: Padding
    """
    The space surrounding the entire display, accounting for system UI like notches \
    and status bars.
    """

    view_padding: Padding
    """
    Similar to :attr:`padding`, but includes padding that is always reserved (even \
    when the system UI is hidden).
    """

    view_insets: Padding
    """
    Areas obscured by system UI overlays, such as the on-screen keyboard or system \
    gesture areas.
    """

    device_pixel_ratio: float
    """
    The number of device pixels for each logical pixel.
    """

    orientation: Orientation
    """
    The orientation of the page.
    """

    always_use_24_hour_format: bool = False
    """
    Whether to use 24-hour format when formatting time.

    Note:
        The behavior of this flag is different across platforms:

        - On Android this flag is reported directly from the user settings called
            "Use 24-hour format". It applies to any locale used by the application,
            whether it is the system-wide locale, or the custom locale set by the
            application.
        - On iOS this flag is set to true when the user setting called "24-Hour Time"
            is set or the system-wide locale's default uses 24-hour
            formatting.
    """


@dataclass
class PageResizeEvent(Event["BasePage"]):
    """
    Event fired when the size of the containing window or browser is changed.

    Typically used to adapt layout dynamically in response to resizes,
    such as switching between compact and expanded views in a responsive design.
    """

    width: float
    """
    The new width of the page in logical pixels.
    """

    height: float
    """
    The new height of the page in logical pixels.
    """


@control(
    "BasePage",
    isolated=True,
    kw_only=True,
)
class BasePage(AdaptiveControl):
    """
    A visual container representing a top-level view in a Flet application.

    `BasePage` serves as the base class for :class:`~flet.Page` and \
    :class:`~flet.MultiView`,
    and provides a unified surface for rendering application content, app bars,
    navigation elements, dialogs, overlays, and more. It manages one or more
    :class:`~flet.View` instances and exposes high-level layout,
    scrolling, and theming properties.

    Unlike lower-level layout controls (e.g., :class:`~flet.Column`,
    :class:`~flet.Container`), :class:`~flet.BasePage` represents
    an entire logical view or screen of the app. It provides direct access
    to view-level controls such as :class:`~flet.AppBar`, :class:`~flet.NavigationBar`,
    :class:`~flet.FloatingActionButton`, and supports system-level events like window
    resizing and media changes.

    This class is not intended to be used directly in most apps; instead,
    use :class:`~flet.Page` or :class:`~flet.MultiView`, which extend this base
    functionality.
    """

    views: list[View] = field(default_factory=lambda: [View()])
    """
    A list of views managed by the page.

    Each :class:`~flet.View` represents a distinct navigation state or screen
    in the application.

    The first view in the list is considered the active one by default.
    """

    theme_mode: Optional[ThemeMode] = ThemeMode.SYSTEM
    """
    The page's theme mode.
    """

    theme: Optional["Theme"] = None
    """
    Customizes the theme of the application when in light theme mode. Currently, a \
    theme can only be automatically generated from a "seed" color. For example, to \
    generate light theme from a green color.
    """

    dark_theme: Optional["Theme"] = None
    """
    Customizes the theme of the application when in dark theme mode.
    """

    theme_animation_style: Optional[AnimationStyle] = None
    """
    Overrides the default animation style used when the application's theme
    is changed (for example, when :attr:`theme_mode` switches between light
    and dark).

    Tip:
        Use :meth:`flet.AnimationStyle.no_animation` to disable the theme
        transition entirely.
    """

    locale_configuration: Optional[LocaleConfiguration] = None
    """
    Configures supported locales and the current locale.
    """

    show_semantics_debugger: bool = False
    """
    Whether to turn on an overlay that shows the accessibility information reported by \
    the framework.
    """

    title: Optional[str] = None
    """
    Page or window title.
    """

    enable_screenshots: bool = False
    """
    Enable taking screenshots of the entire page with `take_screenshot` method.
    """

    on_resize: Optional[EventHandler["PageResizeEvent"]] = None
    """
    Called when a user resizes a browser or native OS window containing Flet app

    Example:
        ```python
        def main(page: ft.Page):
            def handle_page_size(e):
                print("New page size:", page.window.width, page.window_height)

            page.on_resize = handle_page_size
        ```
    """

    on_media_change: Optional[EventHandler[PageMediaData]] = None
    """
    Called when :attr:`media` has changed.
    """

    media: Annotated[PageMediaData, ClientPolicy.WRITABLE] = field(
        default_factory=lambda: PageMediaData(
            padding=Padding.zero(),
            view_padding=Padding.zero(),
            view_insets=Padding.zero(),
            device_pixel_ratio=0,
            orientation=Orientation.PORTRAIT,
            always_use_24_hour_format=False,
        )
    )
    """
    The current environmental metrics of the page or window.

    This data is updated whenever the platform window or layout changes,
    such as when rotating a device, resizing a browser window, or adjusting
    system UI elements like the keyboard or safe areas.
    """

    width: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Page width in logical pixels.

    Note:
        - This property is read-only.
        - To get or set the full window height including window chrome (e.g.,
            title bar and borders) when running a Flet app on desktop,
            use the :attr:`flet.Window.width` property of :attr:`flet.Page.window` \
            instead.
    """

    height: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Page height in logical pixels.

    Note:
        - This property is read-only.
        - To get or set the full window height including window chrome (e.g.,
            title bar and borders) when running a Flet app on desktop,
            use the :attr:`flet.Window.height` property of
            :attr:`flet.Page.window` instead.
    """

    _overlay: "Overlay" = field(default_factory=lambda: Overlay())
    _dialogs: "Dialogs" = field(default_factory=lambda: Dialogs())

    def __resolved_views(self) -> list[View]:
        views = unwrap_component(self.views)
        if isinstance(views, View):
            return [views]
        return [unwrap_component(v) for v in views]

    def __root_view(self) -> View:
        """
        Return the root view of this page container.

        Returns:
            The first :class:`~flet.View` in :attr:`views`.

        Raises:
            RuntimeError: If no views are available.
        """

        views = self.__resolved_views()
        if len(views) == 0:
            raise RuntimeError("views list is empty.")
        return views[0]

    def __top_view(self) -> View:
        """
        Return the top-most (active) view in the view stack.

        Returns:
            The last :class:`~flet.View` in :attr:`views`.

        Raises:
            RuntimeError: If no views are available.
        """

        views = self.__resolved_views()
        if len(views) == 0:
            raise RuntimeError("views list is empty.")
        return views[-1]

    def update(self, *controls: Control) -> None:
        """
        Push pending updates to the connected client.

        Args:
            *controls: Specific controls to update. When omitted, updates this
                page object.
        """

        if len(controls) == 0:
            self.page.update(self)
        else:
            self.page.update(*controls)

    def add(self, *controls: Control) -> None:
        """
        Adds controls to the page.

        Example:
        ```python
        page.add(ft.Text("Hello!"), ft.FilledButton("Button"))
        ```

        Raises:
            ValueError: If one of these controls fails validation, in which case
                none of them is added. Also if another control on the page does, as
                :meth:`update` raises it; these ones are added then.
        """
        before = list(self.controls)
        self.controls.extend(controls)
        self._send_added(self, self.controls, before, controls)

    def insert(self, at: int, *controls: Control) -> None:
        """
        Inserts controls at specific index of `page.controls` list.

        Raises:
            ValueError: If one of these controls fails validation, in which case
                none of them is inserted. Also if another control on the page does,
                as :meth:`update` raises it; these ones are inserted then.
        """
        before = list(self.controls)
        n = at
        for c in controls:
            self.controls.insert(n, c)
            n += 1
        self._send_added(self, self.controls, before, controls)

    def _send_added(
        self,
        owner: BaseControl,
        items: list[BaseControl],
        before: list[BaseControl],
        added: Sequence[BaseControl],
    ) -> None:
        """
        Sends controls just added to a list, or restores the list if the update
        fails before it's sent.

        Left in the list, an invalid control would stop every later update of
        `owner`.

        Args:
            owner: The control to update, which holds the list.
            items: The list.
            before: The items it had before.
            added: The controls added to it.
        """
        try:
            owner._internal_update()
        except Exception:
            try:
                index = self.page.session.index
            except RuntimeError:
                index = {}
            if not all(index.get(control._i) is control for control in added):
                items[:] = before
            raise

    def remove(self, *controls: Control) -> None:
        """
        Removes specific controls from `page.controls` list.
        """
        for c in controls:
            self.controls.remove(c)
        self._internal_update()

    def remove_at(self, index: int) -> None:
        """
        Remove controls from `page.controls` list at specific index.
        """
        self.controls.pop(index)
        self._internal_update()

    def clean(self) -> None:
        """
        Remove all root view controls and send update to the client.
        """

        self.controls.clear()
        self._internal_update()

    async def scroll_to(
        self,
        offset: Optional[Number] = None,
        delta: Optional[Number] = None,
        scroll_key: Union[ScrollKey, str, int, float, bool, None] = None,
        duration: Optional[DurationValue] = None,
        curve: Optional[AnimationCurve] = None,
    ) -> None:
        """
        Moves scroll position to either absolute `offset`, relative `delta` or jump to \
        the control with specified `scroll_key`.

        See :meth:`flet.Column.scroll_to` for method details
        and examples.
        """
        await self.__root_view().scroll_to(
            offset=offset,
            delta=delta,
            scroll_key=scroll_key,
            duration=duration,
            curve=curve,
        )

    def show_dialog(self, dialog: DialogControl) -> None:
        """
        Displays a dialog and manages its dismissal lifecycle.

        This method adds the specified `dialog` to the active dialog stack
        and renders it on the page.
        The :attr:`flet.DialogControl.on_dismiss` handler of the dialog
        is temporarily wrapped to ensure the dialog is removed from the stack and
        its dismissal event is triggered appropriately.

        Args:
            dialog: The dialog instance to display. Must not yet be open.

        Raises:
            RuntimeError: If the specified dialog is already open.
            ValueError: If the dialog fails validation, in which case it isn't
                opened. Also if another control on the page does, as :meth:`update`
                raises it; the dialog is opened then.
        """
        if dialog in self._dialogs.controls:
            raise RuntimeError("Dialog is already opened")

        previous_parent = dialog.__dict__.get("_parent")
        dialog.open = True
        self._prepare_dialog(dialog)

        before = list(self._dialogs.controls)
        self._dialogs.controls.append(dialog)
        try:
            self._send_added(self._dialogs, self._dialogs.controls, before, [dialog])
        except Exception:
            if not any(item is dialog for item in self._dialogs.controls):
                dialog.open = False
                self._restore_dialog_on_dismiss(dialog)
                dialog._parent = previous_parent
            raise

    def pop_dialog(self) -> Optional[DialogControl]:
        """
        Closes the most recently opened dialog.

        This method searches the active dialog stack for the topmost dialog
        that is currently open, marks it as closed, updates its state,
        and returns the closed dialog.

        Returns:
            The closed dialog instance if one was found, otherwise `None`.
        """
        dialog = next(
            (dlg for dlg in reversed(self._dialogs.controls) if dlg.open), None
        )
        if not dialog:
            return None
        dialog.open = False
        dialog._internal_update()
        return dialog

    def _prepare_dialog(self, dialog: DialogControl) -> None:
        self._set_dialog_parent(dialog)
        self._wrap_dialog_on_dismiss(dialog)

    def _set_dialog_parent(self, dialog: DialogControl) -> None:
        dialog._parent = weakref.ref(self._dialogs)

    def _get_original_dialog_on_dismiss(self, dialog: DialogControl):
        wrapper = getattr(dialog, _MANAGED_DIALOG_DISMISS_WRAPPER, None)
        if wrapper is not None and dialog.on_dismiss is wrapper:
            return getattr(dialog, _MANAGED_DIALOG_DISMISS_ORIGINAL, None)
        return dialog.on_dismiss

    def _wrap_dialog_on_dismiss(self, dialog: DialogControl) -> None:
        original_on_dismiss = self._get_original_dialog_on_dismiss(dialog)

        async def wrapped_on_dismiss(*args):
            # Keep the dialog mounted until Flutter reports dismiss. Removing it
            # earlier can drop the post-animation dismiss callback entirely.
            self._restore_dialog_on_dismiss(dialog)
            self._remove_dialog(dialog)
            e = args[0]
            if (
                original_on_dismiss and (e.data is None or e.data)
                # e.data == True for TimePicker and DatePicker if they were
                # dismissed without changing the value
            ):
                await dialog._trigger_event("dismiss", e)
            # Removal already sent its patch. Any user callback ran as a
            # separate event with its own auto-update.
            context.mark_update_called()

        setattr(dialog, _MANAGED_DIALOG_DISMISS_ORIGINAL, original_on_dismiss)
        setattr(dialog, _MANAGED_DIALOG_DISMISS_WRAPPER, wrapped_on_dismiss)
        dialog.on_dismiss = wrapped_on_dismiss

    def _restore_dialog_on_dismiss(self, dialog: DialogControl) -> None:
        original_on_dismiss = getattr(dialog, _MANAGED_DIALOG_DISMISS_ORIGINAL, None)
        if hasattr(dialog, _MANAGED_DIALOG_DISMISS_ORIGINAL):
            delattr(dialog, _MANAGED_DIALOG_DISMISS_ORIGINAL)
        if hasattr(dialog, _MANAGED_DIALOG_DISMISS_WRAPPER):
            delattr(dialog, _MANAGED_DIALOG_DISMISS_WRAPPER)
        dialog.on_dismiss = original_on_dismiss

    def _remove_dialog(self, dialog: DialogControl) -> None:
        if dialog in self._dialogs.controls:
            self._dialogs.controls.remove(dialog)
            self._dialogs._internal_update()

    async def show_drawer(self):
        """
        Show the drawer.

        Raises:
            ValueError: If no :attr:`drawer` is defined.
        """
        await self.__top_view().show_drawer()

    async def close_drawer(self):
        """
        Close the drawer.
        """
        await self.__top_view().close_drawer()

    async def show_end_drawer(self):
        """
        Show the end drawer.

        Raises:
            ValueError: If no :attr:`end_drawer` is defined.
        """
        await self.__top_view().show_end_drawer()

    async def close_end_drawer(self):
        """
        Close the end drawer.
        """
        await self.__top_view().close_end_drawer()

    async def take_screenshot(
        self,
        pixel_ratio: Optional[Number] = None,
        delay: Optional[DurationValue] = None,
    ) -> bytes:
        """
        Captures a screenshot of the entire page with overlays.

        Args:
            pixel_ratio: A pixel ratio of the captured screenshot.
                If `None`, device-specific pixel ratio will be used.
            delay: A delay before taking a screenshot.
                The delay will be 20 milliseconds if not specified.

        Returns:
            Screenshot in PNG format.
        """
        return await self._invoke_method(
            "take_screenshot", arguments={"pixel_ratio": pixel_ratio, "delay": delay}
        )

    async def take_animation(
        self,
        name: str,
        frame_delays_ms: list[int],
        pixel_ratio: Optional[Number] = None,
    ) -> list[bytes]:
        """
        Captures an animated sequence of page screenshots in a single
        round-trip. Each entry in `frame_delays_ms` is the delay in
        milliseconds to wait before capturing that frame. The wait and
        capture loop runs entirely on the Flutter side, so animation
        timing isn't distorted by Python-Flutter RPC latency the way it
        is with a Python-driven `take_screenshot` loop.

        Requires `enable_screenshots` = `True`.

        Args:
            name: Name prefix for the captured frames (for debugging).
            frame_delays_ms: Per-frame delays in milliseconds. The list
                length determines the number of frames captured.
            pixel_ratio: A pixel ratio of the captured frames.
                If `None`, device-specific pixel ratio will be used.

        Returns:
            List of PNG-encoded frames, one per entry in `frame_delays_ms`.
        """
        return await self._invoke_method(
            "take_animation",
            arguments={
                "name": name,
                "frame_delays_ms": frame_delays_ms,
                "pixel_ratio": pixel_ratio,
            },
        )

    # overlay
    @property
    def overlay(self) -> list[BaseControl]:
        """
        The list of overlay controls rendered above page content.
        """

        return self._overlay.controls

    # controls
    @property
    def controls(self) -> list[BaseControl]:
        """
        Root view content controls displayed by this page.
        """

        return self.__root_view().controls

    @controls.setter
    def controls(self, value: list[BaseControl]):
        self.__root_view().controls = value

    # appbar
    @property
    def appbar(self) -> "Union[AppBar, CupertinoAppBar, None]":
        """
        Gets or sets the top application bar (:class:`~flet.AppBar` or \
        :class:`~flet.CupertinoAppBar`) for the view.

        The app bar typically displays the page title and optional actions
        such as navigation icons, menus, or other interactive elements.
        """
        return self.__root_view().appbar

    @appbar.setter
    def appbar(self, value: "Union[AppBar, CupertinoAppBar, None]"):
        self.__root_view().appbar = value

    # extend_body_behind_appbar
    @property
    def extend_body_behind_appbar(self) -> bool:
        """
        Whether the :attr:`appbar` overlays the root view's body.

        See :attr:`flet.View.extend_body_behind_appbar`.
        """
        return self.__root_view().extend_body_behind_appbar

    @extend_body_behind_appbar.setter
    def extend_body_behind_appbar(self, value: bool):
        self.__root_view().extend_body_behind_appbar = value

    # extend_body_behind_bottom_bar
    @property
    def extend_body_behind_bottom_bar(self) -> bool:
        """
        Whether the :attr:`navigation_bar` or :attr:`bottom_appbar` overlays the
        root view's body.

        See :attr:`flet.View.extend_body_behind_bottom_bar`.
        """
        return self.__root_view().extend_body_behind_bottom_bar

    @extend_body_behind_bottom_bar.setter
    def extend_body_behind_bottom_bar(self, value: bool):
        self.__root_view().extend_body_behind_bottom_bar = value

    # bottom_appbar
    @property
    def bottom_appbar(self) -> Optional[BottomAppBar]:
        """
        Bottom app bar displayed in the root view.
        """

        return self.__root_view().bottom_appbar

    @bottom_appbar.setter
    def bottom_appbar(self, value: Optional[BottomAppBar]):
        self.__root_view().bottom_appbar = value

    # navigation_bar
    @property
    def navigation_bar(
        self,
    ) -> "Optional[Union[NavigationBar, CupertinoNavigationBar]]":
        """
        Bottom navigation bar for the root view.
        """

        return self.__root_view().navigation_bar

    @navigation_bar.setter
    def navigation_bar(
        self,
        value: "Optional[Union[NavigationBar, CupertinoNavigationBar]]",
    ):
        self.__root_view().navigation_bar = value

    # drawer
    @property
    def drawer(self) -> Optional[NavigationDrawer]:
        """
        Navigation drawer opened from the leading edge.
        """

        return self.__root_view().drawer

    @drawer.setter
    def drawer(self, value: Optional[NavigationDrawer]):
        self.__root_view().drawer = value

    # end_drawer
    @property
    def end_drawer(self) -> Optional[NavigationDrawer]:
        """
        Navigation drawer opened from the trailing edge.
        """

        return self.__root_view().end_drawer

    @end_drawer.setter
    def end_drawer(self, value: Optional[NavigationDrawer]):
        self.__root_view().end_drawer = value

    # decoration
    @property
    def decoration(self) -> Optional[BoxDecoration]:
        """
        Background decoration of the root view container.
        """

        return self.__root_view().decoration

    @decoration.setter
    def decoration(self, value: Optional[BoxDecoration]):
        self.__root_view().decoration = value

    # foreground_decoration
    @property
    def foreground_decoration(self) -> Optional[BoxDecoration]:
        """
        Foreground decoration painted above root view content.
        """

        return self.__root_view().foreground_decoration

    @foreground_decoration.setter
    def foreground_decoration(self, value: Optional[BoxDecoration]):
        self.__root_view().foreground_decoration = value

    # floating_action_button
    @property
    def floating_action_button(self) -> Optional[FloatingActionButton]:
        """
        Floating action button shown for the root view.
        """

        return self.__root_view().floating_action_button

    @floating_action_button.setter
    def floating_action_button(self, value: Optional[FloatingActionButton]):
        self.__root_view().floating_action_button = value

    # floating_action_button_location
    @property
    def floating_action_button_location(
        self,
    ) -> Optional[Union[FloatingActionButtonLocation, OffsetValue]]:
        """
        Placement of the floating action button in the root view.
        """

        return self.__root_view().floating_action_button_location

    @floating_action_button_location.setter
    def floating_action_button_location(
        self, value: Optional[Union[FloatingActionButtonLocation, OffsetValue]]
    ):
        self.__root_view().floating_action_button_location = value

    # horizontal_alignment
    @property
    def horizontal_alignment(self) -> CrossAxisAlignment:
        """
        Horizontal alignment of root view child controls.
        """

        return self.__root_view().horizontal_alignment

    @horizontal_alignment.setter
    def horizontal_alignment(self, value: CrossAxisAlignment):
        self.__root_view().horizontal_alignment = value

    # vertical_alignment
    @property
    def vertical_alignment(self) -> MainAxisAlignment:
        """
        Vertical alignment of root view child controls.
        """

        return self.__root_view().vertical_alignment

    @vertical_alignment.setter
    def vertical_alignment(self, value: MainAxisAlignment):
        self.__root_view().vertical_alignment = value

    # spacing
    @property
    def spacing(self) -> Number:
        """
        Default spacing between root view child controls.
        """

        return self.__root_view().spacing

    @spacing.setter
    def spacing(self, value: Number):
        self.__root_view().spacing = value

    # padding
    @property
    def padding(self) -> Optional[PaddingValue]:
        """
        Inner padding for the root view content.
        """

        return self.__root_view().padding

    @padding.setter
    def padding(self, value: Optional[PaddingValue]):
        self.__root_view().padding = value

    # bgcolor
    @property
    def bgcolor(self) -> Optional[ColorValue]:
        """
        Background color of the root view.
        """

        return self.__root_view().bgcolor

    @bgcolor.setter
    def bgcolor(self, value: Optional[ColorValue]):
        self.__root_view().bgcolor = value

    # scroll
    @property
    def scroll(self) -> Optional[Union[ScrollMode, Scrollbar]]:
        """
        Scroll behavior mode for root view content.
        """

        return self.__root_view().scroll

    @scroll.setter
    def scroll(self, value: Optional[Union[ScrollMode, Scrollbar]]):
        self.__root_view().scroll = value

    @property
    def drag_devices(self) -> Optional[list[PointerDeviceType]]:
        """
        Default drag devices for the root view and its descendants, even when
        the page itself does not scroll. See :attr:`~flet.View.drag_devices`.
        """
        return self.__root_view().drag_devices

    @drag_devices.setter
    def drag_devices(self, value: Optional[list[PointerDeviceType]]):
        self.__root_view().drag_devices = value

    @property
    def scroll_physics(self) -> Optional[ScrollPhysics]:
        """The root view's :attr:`~flet.View.scroll_physics`."""
        return self.__root_view().scroll_physics

    @scroll_physics.setter
    def scroll_physics(self, value: Optional[ScrollPhysics]):
        self.__root_view().scroll_physics = value

    @property
    def drag_start_behavior(self) -> Optional[DragStartBehavior]:
        """The root view's :attr:`~flet.View.drag_start_behavior`."""
        return self.__root_view().drag_start_behavior

    @drag_start_behavior.setter
    def drag_start_behavior(self, value: Optional[DragStartBehavior]):
        self.__root_view().drag_start_behavior = value

    # auto_scroll
    @property
    def auto_scroll(self) -> bool:
        """
        Whether root view should auto-scroll to the end on content changes.
        """

        return self.__root_view().auto_scroll

    @auto_scroll.setter
    def auto_scroll(self, value: bool):
        self.__root_view().auto_scroll = value

    # services
    @property
    def services(self) -> list[Service]:
        """
        Service instances attached to the root view lifecycle.
        """

        return self.__root_view().services

    @services.setter
    def services(self, value: list[Service]):
        self.__root_view().services = value

    # size listeners (used by `use_page_size()`)
    def _add_resize_listener(
        self, listener: Callable[[Size], None]
    ) -> Callable[[], None]:
        """
        Call `listener` with the new size whenever the page is resized, whether
        or not :attr:`on_resize` is set.

        Returns:
            A function that removes the listener.
        """

        listeners: list[Callable[[Size], None]] = vars(self).setdefault(
            "_resize_listeners", []
        )
        listeners.append(listener)

        def remove():
            if listener in listeners:
                listeners.remove(listener)

        return remove

    def before_event(self, e: ControlEvent):
        if isinstance(e, PageResizeEvent):
            size = Size(e.width, e.height)
            for listener in list(vars(self).get("_resize_listeners", ())):
                listener(size)
        return super().before_event(e)

    # Magic methods
    def __contains__(self, item: Control) -> bool:
        return item in self.controls


@control("Overlay")
class Overlay(BaseControl):
    """
    Internal container for controls displayed above main page content.
    """

    controls: list[BaseControl] = field(default_factory=list)
    """
    Overlay controls rendered in stacking order.
    """

    def init(self):
        super().init()
        self._internals["host_positioned"] = True


@control("Dialogs")
class Dialogs(BaseControl):
    """
    Internal container tracking dialogs currently managed by a page.
    """

    controls: list[DialogControl] = field(default_factory=list)
    """
    Stack of active dialog controls.
    """
