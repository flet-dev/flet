from dataclasses import dataclass
from enum import Enum
from typing import Annotated, Optional

from flet.controls.alignment import Alignment
from flet.controls.base_control import BaseControl, ClientPolicy, control
from flet.controls.control_event import Event, EventControlType, EventHandler
from flet.controls.types import (
    Brightness,
    ColorValue,
    Number,
)

__all__ = ["Window", "WindowEvent", "WindowEventType", "WindowResizeEdge"]


class WindowEventType(Enum):
    """
    Type of native desktop window event.

    Values are reported in :attr:`flet.WindowEvent.type` and
    delivered by :attr:`flet.Window.on_event`. Event availability
    depends on the operating system and underlying window manager.
    """

    CLOSE = "close"
    """The OS requested the window to close."""

    FOCUS = "focus"
    """The window became focused."""

    BLUR = "blur"
    """The window lost focus."""

    HIDE = "hide"
    """The window became hidden."""

    SHOW = "show"
    """The window became visible."""

    MAXIMIZE = "maximize"
    """The window was maximized."""

    UNMAXIMIZE = "unmaximize"
    """The window exited maximized state."""

    MINIMIZE = "minimize"
    """The window was minimized."""

    RESTORE = "restore"
    """The window was restored from a minimized state."""

    RESIZE = "resize"
    """The window size is changing."""

    RESIZED = "resized"
    """The window size changed."""

    MOVE = "move"
    """The window position is changing."""

    MOVED = "moved"
    """The window position changed."""

    LEAVE_FULL_SCREEN = "leave-full-screen"
    """The window exited full-screen mode."""

    ENTER_FULL_SCREEN = "enter-full-screen"
    """The window entered full-screen mode."""


class WindowResizeEdge(Enum):
    """
    Edge or corner used by :meth:`flet.Window.start_resizing`.

    The selected value defines which resize handle is used when initiating
    native window resizing programmatically.
    """

    TOP = "top"
    """Top edge."""

    LEFT = "left"
    """Left edge."""

    RIGHT = "right"
    """Right edge."""

    BOTTOM = "bottom"
    """Bottom edge."""

    TOP_LEFT = "topLeft"
    """Top-left corner."""

    BOTTOM_LEFT = "bottomLeft"
    """Bottom-left corner."""

    TOP_RIGHT = "topRight"
    """Top-right corner."""

    BOTTOM_RIGHT = "bottomRight"
    """Bottom-right corner."""


@dataclass
class WindowEvent(Event[EventControlType]):
    """
    Payload for :attr:`flet.Window.on_event` callbacks.
    """

    type: WindowEventType
    """
    Native event kind emitted by the desktop window backend.
    """


# TODO: raise FletExceptions when a method cant be called on the running platform
@control(
    "Window",
)
class Window(BaseControl):
    """
    Controls the app window.

    Limitation:
        This control is for Desktop platforms (macOS, Windows, Linux) only.
    """

    bgcolor: Optional[ColorValue] = None
    """
    Sets background color of an application window.

    Tip:
        Can be used together with :attr:`flet.Page.bgcolor` to make
        a window transparent.

    Limitation:
        On Linux, a compositor must already be running when the app starts.
        The window's visual is chosen once before the window is created and
        cannot be swapped afterwards, so an app that starts before its
        compositor stays opaque until it is restarted.
    """

    width: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the width of the app window.
    """

    height: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the height of the app window.
    """

    top: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the vertical position of a native OS window - a distance in virtual pixels \
    from the top edge of the screen.
    """

    left: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the horizontal position of the app window - a distance in virtual pixels \
    from the left edge of the screen.
    """

    max_width: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the maximum width of the app window, measured like
    :attr:`flet.Window.width`.

    `None` means no limit.
    """

    max_height: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the maximum height of the app window, measured like
    :attr:`flet.Window.height`.

    `None` means no limit.
    """

    min_width: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the minimum width of the app window, measured like
    :attr:`flet.Window.width`.

    `None` means no limit.
    """

    min_height: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
    """
    Defines the minimum height of the app window, measured like
    :attr:`flet.Window.height`.

    `None` means no limit.
    """

    opacity: Annotated[Number, ClientPolicy.WRITABLE] = 1.0
    """
    Defines the opacity of the app window.

    Raises:
        ValueError: If it is not between `0.0` and `1.0` inclusive.
    """

    aspect_ratio: Optional[Number] = None
    """
    Defines the aspect ratio of the app window.
    """

    brightness: Optional[Brightness] = None
    """
    The brightness of a app window.
    """

    maximized: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Whether the app window is maximized.

    Set to `True` to maximize programmatically.
    """

    minimized: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Whether the app window is minimized.

    Set to `True` to minimize programmatically.
    """

    minimizable: Annotated[bool, ClientPolicy.WRITABLE] = True
    """
    Whether the app window can be minimized through the window's "Minimize" button.
    """

    maximizable: Annotated[bool, ClientPolicy.WRITABLE] = True
    """
    Whether to hide/disable app window's "Maximize" button.
    """

    resizable: Annotated[bool, ClientPolicy.WRITABLE] = True
    """
    Whether the app window can be resized.
    """

    movable: Annotated[bool, ClientPolicy.WRITABLE] = True
    """
    Whether the app window can be moved.

    Limitation:
        Has effect on macOS only.
    """

    full_screen: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Whether to switch the app's window to fullscreen mode.
    """

    always_on_top: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Whether the app window should always be displayed on top of other windows/apps.
    """

    always_on_bottom: bool = False
    """
    Whether the app window should always be displayed below other windows.

    Limitation:
        Has effect on Linux and Windows only.
    """

    prevent_close: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Set to `True` to intercept the native close signal.

    Could be used to implement app exit confirmation logic.

    On macOS, quitting the app with <kbd>Cmd</kbd>+<kbd>Q</kbd>, the app menu or the
    Dock is intercepted too and reported the same way, as a
    :attr:`flet.WindowEventType.CLOSE` event in :attr:`on_event`.
    """

    skip_task_bar: bool = False
    """
    Whether the app window should be hidden from the
    Task Bar (on Windows) or Dock (on macOS).

    Note:
        On Windows 11, the window is also hidden from the Alt+Tab switcher, so a
        window that is minimized while hidden can only be restored by the app itself.
        Keep a way to bring it back, such as a tray icon.
    """

    title_bar_hidden: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Whether to hide the app window's title bar.
    """

    title_bar_buttons_hidden: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Whether to hide the app window's title bar buttons.

    Limitation:
        Has effect on macOS only.
    """

    frameless: Annotated[bool, ClientPolicy.WRITABLE] = False
    """
    Whether the app window should be frameless.
    """

    progress_bar: Optional[Number] = None
    """
    The value from `0.0` to `1.0` to display a progress bar on Task Bar or Dock.
    """

    focused: Annotated[bool, ClientPolicy.WRITABLE] = True
    """
    Whether the app window should be focused.

    Set to `True` to focus programmatically.
    """

    visible: Annotated[bool, ClientPolicy.WRITABLE] = True
    """
    Whether to make the app window visible.

    Can be of use when the app starts as hidden.
    """

    shadow: bool = True
    """
    Whether to display a shadow around the app window.
    """

    alignment: Optional[Alignment] = None
    """
    Defines the alignment of the app window.
    """

    badge_label: Optional[str] = None
    """
    Sets a badge label on the app window.

    Limitation:
        Has effect on macOS only.
    """

    icon: Optional[str] = None
    """
    The icon of the app window.

    The file should have the `.ico` extension.

    Limitation:
        Has effect on Windows only.
    """

    ignore_mouse_events: bool = False
    """
    Whether the app window should ignore mouse events, passing them to the window \
    below it. If this window has focus, it will still receive keyboard events.
    """

    on_event: Optional[EventHandler[WindowEvent]] = None
    """
    Called when app window changes its state.
    For example, when the window is maximized or minimized.
    """

    def __post_init__(self, ref) -> None:
        super().__post_init__(ref)
        self._i = 2
        if self.opacity < 0.0 or self.opacity > 1.0:
            raise ValueError(
                f"opacity must be between 0.0 and 1.0 inclusive, got {self.opacity}"
            )

    async def wait_until_ready_to_show(self):
        """
        Waits until the app window is ready to show.
        """
        await self._invoke_method("wait_until_ready_to_show")

    async def destroy(self):
        """
        Destroys the app window.
        """
        await self._invoke_method("destroy")

    async def center(self):
        """
        Centers the app window.
        """
        await self._invoke_method("center")

    async def close(self):
        """
        Requests graceful closing of the app window.

        This sends a native close request equivalent to pressing the window
        close button. If :attr:`prevent_close` is enabled, the close may be
        intercepted and reported via :attr:`on_event` with
        :attr:`flet.WindowEventType.CLOSE`.
        """
        await self._invoke_method("close")

    async def to_front(self):
        """
        Brings the app window to the front.
        """
        await self._invoke_method("to_front")

    async def start_dragging(self):
        """
        Starts dragging the app window.
        """
        await self._invoke_method("start_dragging")

    async def start_resizing(self, edge: WindowResizeEdge):
        """
        Starts resizing the app window.
        """
        await self._invoke_method("start_resizing", {"edge": edge})
