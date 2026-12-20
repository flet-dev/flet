import asyncio
import contextlib
import logging
import math
import weakref
from dataclasses import dataclass, field
from io import BytesIO
from typing import Annotated, Any, Optional

import flet as ft
from flet_charts.matplotlib_chart_canvas import (
    MatplotlibChartCanvas,
    MatplotlibChartCanvasResizeEvent,
)

_MATPLOTLIB_IMPORT_ERROR: Optional[Exception] = None

try:
    import matplotlib  # type: ignore[import]
    from matplotlib.figure import Figure  # type: ignore[import]

    matplotlib.use("module://flet_charts.matplotlib_backends.backend_flet_agg")
except Exception as e:  # pragma: no cover - depends on optional dependency
    matplotlib = None  # type: ignore[assignment]
    Figure = Any  # type: ignore[assignment]
    _MATPLOTLIB_IMPORT_ERROR = e

__all__ = [
    "MatplotlibChart",
    "MatplotlibChartMessageEvent",
    "MatplotlibChartToolbarButtonsUpdateEvent",
]

logger = logging.getLogger("flet-charts.matplotlib")

figure_cursors = {
    "default": None,
    "pointer": ft.MouseCursor.CLICK,
    "crosshair": ft.MouseCursor.PRECISE,
    "move": ft.MouseCursor.MOVE,
    "wait": ft.MouseCursor.WAIT,
    "ew-resize": ft.MouseCursor.RESIZE_LEFT_RIGHT,
    "ns-resize": ft.MouseCursor.RESIZE_UP_DOWN,
}


_figure_sizes: weakref.WeakKeyDictionary[Figure, tuple[float, float]] = (
    weakref.WeakKeyDictionary()
)
"""
Initial size of each displayed figure, in logical pixels. A figure takes the size
of its canvas once displayed, so its initial size can't be read later.
"""


def _initial_size(figure: Figure) -> tuple[float, float]:
    """
    Get the size a figure had when it was first displayed.

    Args:
        figure: A Matplotlib figure.

    Returns:
        Its width and height in logical pixels.
    """

    size = _figure_sizes.get(figure)
    if size is None:
        dpr = getattr(figure.canvas, "device_pixel_ratio", 1)
        size = (float(figure.bbox.width / dpr), float(figure.bbox.height / dpr))
        _figure_sizes[figure] = size
    return size


def _require_matplotlib() -> None:
    """
    Ensure optional matplotlib dependency is available.

    Raises:
        ModuleNotFoundError: If `matplotlib` is not installed, or is installed
            but could not be imported.
    """

    if matplotlib is None:
        raise ModuleNotFoundError(
            'MatplotlibChart requires the "matplotlib" Python package, which '
            f"could not be imported: {_MATPLOTLIB_IMPORT_ERROR!r}"
        ) from _MATPLOTLIB_IMPORT_ERROR


@dataclass
class MatplotlibChartMessageEvent(ft.Event["MatplotlibChart"]):
    """
    Event carrying status text produced by the Matplotlib backend.
    """

    message: str
    """
    Message text.
    """


@dataclass
class MatplotlibChartToolbarButtonsUpdateEvent(ft.Event["MatplotlibChart"]):
    """
    Event describing enabled/disabled state changes for toolbar navigation buttons.
    """

    back_enabled: bool
    """
    Whether Back button is enabled or not.
    """
    forward_enabled: bool
    """
    Whether Forward button is enabled or not.
    """


def _forget_children(control: ft.BaseControl) -> None:
    """
    Drop the snapshots of a replaced control's children.

    The differ unmounts the children found in these snapshots together with the
    control, which must not happen to children its replacement has taken over.

    Args:
        control: The control that was replaced.
    """

    for name in ("__prev_lists", "__prev_dicts", "__prev_classes"):
        if hasattr(control, name):
            delattr(control, name)


class _MatplotlibChartEngine:
    """
    Live state of a displayed :class:`MatplotlibChart`.

    In a declarative app each render creates a new `MatplotlibChart`, while the
    displayed controls, the connection to the figure and the frame stream must
    outlive it. They are kept here, and a chart hands its engine over to the
    instance that replaces it.

    The engine is what Matplotlib's figure manager sees as a "web socket".
    """

    def __init__(self, owner: "MatplotlibChart"):
        self.owner = owner
        """The chart currently in the page."""

        self.figure = owner.figure
        self.dpr = owner.page.media.device_pixel_ratio
        logger.debug(f"DPR: {self.dpr}")
        # Local transports (embedded native, Pyodide, dev socket) move
        # DataChannel bytes at memcpy speed, so skip diffing + PNG encoding
        # and stream raw RGBA full frames instead. Remote WebSocket clients
        # keep the compact PNG full/diff pipeline.
        self.wants_raw_frames = getattr(
            owner.page.session.connection, "local_data_transport", False
        )
        logger.debug(f"wants_raw_frames: {self.wants_raw_frames}")

        self.mpl_canvas = MatplotlibChartCanvas(
            on_resize=self._on_canvas_resize,
            expand=True,
        )
        self._set_figure_size()
        # Rubberband (zoom selection) overlay drawn on top of the chart image.
        self._rubberband = ft.Container(
            visible=False,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.6, ft.Colors.GREY)),
        )
        self.keyboard_listener = ft.KeyboardListener(
            ft.Stack(
                controls=[self.mpl_canvas, self._rubberband],
                expand=True,
            ),
            autofocus=True,
            on_key_down=self._on_key_down,
            on_key_up=self._on_key_up,
        )
        # The cursor is set on a child, as the chart itself can't be changed
        # once a component has rendered it.
        self._cursor_region = ft.GestureDetector(
            self.keyboard_listener, mouse_cursor=ft.MouseCursor.WAIT
        )
        self.content = self._cursor_region

        self.img_count = 1
        self._image_mode = "full"
        self._width = 0
        self._height = 0
        self._waiting = False
        self._receive_queue = asyncio.Queue()
        self._receive_task: Optional[asyncio.Task] = None
        self._main_loop: Optional[asyncio.AbstractEventLoop] = None
        # Incremented when the figure changes, to tell the queued messages of
        # the previous figure apart.
        self._generation = 0
        self._disposed = False

    def set_figure(self, figure: Figure) -> None:
        """
        Display another figure in the same canvas.

        On a displayed chart, the canvas is sent again with the new figure's size
        once the current update is done: the chart is isolated, so the update
        that switched the figure doesn't send it. It can be called from any
        thread.

        Args:
            figure: The figure to display.
        """

        self._detach()
        self.figure = figure
        self._set_figure_size()
        self._generation += 1
        self._waiting = False
        self._image_mode = "full"
        if self._receive_task is not None:
            # Hide a selection being drawn over the previous figure.
            self.send_json(
                {"type": "rubberband", "x0": -1, "y0": -1, "x1": -1, "y1": -1}
            )
            self._attach()
            self._send_resize()
            self._main_loop.call_soon_threadsafe(self._update_canvas)

    def dispose(self) -> None:
        """
        Disconnect from the figure and end the receive loop.
        """

        if self._disposed:
            return
        self._detach()
        # The loop isn't cancelled, as it may be running the event handler
        # that removed the chart.
        self._enqueue(None)
        self._disposed = True

    def _set_figure_size(self) -> None:
        """
        Tell the canvas the figure's initial size, in logical pixels.

        The canvas derives a dimension its parent leaves unbounded, such as the
        height in a scrolling `Column`, from the figure's aspect ratio.
        """

        width, height = _initial_size(self.figure)
        self.mpl_canvas._internals["figure_size"] = {
            "width": width,
            "height": height,
        }

    def _update_canvas(self) -> None:
        """
        Send the canvas, with the current figure's size, to the client.
        """

        if not self._disposed:
            self.mpl_canvas.update()

    def _attach(self) -> None:
        """
        Register with the figure's manager and request the initial image.
        """

        self.figure.canvas.manager.add_web_socket(self)
        self.send_message({"type": "send_image_mode"})
        self.send_message(
            {"type": "set_device_pixel_ratio", "device_pixel_ratio": self.dpr}
        )
        self.send_message({"type": "refresh"})

    def _detach(self) -> None:
        """
        Unregister from the figure's manager.
        """

        manager = self.figure.canvas.manager
        if manager is not None and self in manager.web_sockets:
            manager.remove_web_socket(self)

    def _on_key_down(self, e: ft.KeyDownEvent) -> None:
        """
        Handle key-down notifications from keyboard listener.

        Args:
            e: Keyboard event payload.
        """

        logger.debug(f"ON KEY DOWN: {e}")

    def _on_key_up(self, e: ft.KeyUpEvent) -> None:
        """
        Handle key-up notifications from keyboard listener.

        Args:
            e: Keyboard event payload.
        """

        logger.debug(f"ON KEY UP: {e}")

    async def _receive_loop(self):
        """
        Consume backend messages and apply canvas/state updates.

        Message handling is guarded: applying a frame, and Matplotlib's own
        rendering (which `send_message` runs synchronously, in this task),
        can both raise. Letting that escape would end the loop - nothing
        would drain `_receive_queue` again, so the chart would freeze
        silently and the traceback would only surface later, as an
        unretrieved task exception when the task is garbage-collected.
        """

        while not self._disposed:
            item = await self._receive_queue.get()
            if item is None:
                break
            generation, is_binary, content = item
            if generation != self._generation:
                continue  # sent by a figure that is no longer displayed
            try:
                await self._handle_message(is_binary, content)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Error handling Matplotlib backend message")
                # A draw that raised never produces the frame that clears
                # this gate, so clear it here or no further draw is ever
                # requested.
                self._waiting = False

    async def _handle_message(self, is_binary: bool, content: Any) -> None:
        """
        Apply a single message from the Matplotlib backend.

        Handles both binary image frames and JSON control messages (cursor
        updates, draw requests, rubber-band overlays, status text, and
        toolbar history state).

        Args:
            is_binary: Whether `content` is an image frame rather than JSON.
            content: Frame payload or JSON control message.
        """

        if is_binary:
            # Hand the frame to the client widget - a raw RGBA frame
            # (pre-encoded 0x04 packet) or full PNG replaces the
            # backbuffer, diff PNG composites onto it. `await`
            # here serialises this receive loop on the Dart-side
            # frame-applied ack: matplotlib "draw" notifications that
            # arrive during the round-trip stay queued in
            # `_receive_queue` and are processed after the ack returns,
            # instead of being eagerly dropped against a stale
            # `_waiting=True` gate. This is the same backpressure shape
            # the 0.85 `_invoke_method` round-trip used to provide.
            if isinstance(content, tuple) and content[0] == "raw":
                logger.debug(f"receive_binary(raw, {len(content[1])})")
                await self.mpl_canvas.apply_raw_packet(content[1])
            elif self._image_mode == "full":
                logger.debug(f"receive_binary(full, {len(content)})")
                await self.mpl_canvas.apply_full(bytes(content))
            else:
                logger.debug(f"receive_binary(diff, {len(content)})")
                await self.mpl_canvas.apply_diff(bytes(content))
            self.img_count += 1
            self._waiting = False
        else:
            logger.debug(f"receive_json({content})")
            if content["type"] == "image_mode":
                self._image_mode = content["mode"]
            elif content["type"] == "cursor":
                # A region without a cursor isn't valid, so it always has one.
                self._cursor_region.mouse_cursor = (
                    figure_cursors[content["cursor"]] or ft.MouseCursor.BASIC
                )
                self._cursor_region.update()
            elif content["type"] == "draw" and not self._waiting:
                self._waiting = True
                self.send_message({"type": "draw"})
            elif content["type"] == "rubberband":
                if (
                    content["x0"] != -1
                    and content["y0"] != -1
                    and content["x1"] != -1
                    and content["y1"] != -1
                ):
                    x0 = content["x0"] / self.dpr
                    y0 = self._height - content["y0"] / self.dpr
                    x1 = content["x1"] / self.dpr
                    y1 = self._height - content["y1"] / self.dpr
                    self._rubberband.left = min(x0, x1)
                    self._rubberband.top = min(y0, y1)
                    self._rubberband.width = abs(x1 - x0)
                    self._rubberband.height = abs(y1 - y0)
                    self._rubberband.visible = True
                else:
                    self._rubberband.visible = False
                self._rubberband.update()
            elif content["type"] == "resize":
                self.send_message({"type": "refresh"})
            elif content["type"] == "message":
                await self.owner._trigger_event(
                    "message", {"message": content["message"]}
                )
            elif content["type"] == "history_buttons":
                await self.owner._trigger_event(
                    "toolbar_buttons_update",
                    {
                        "back_enabled": content["Back"],
                        "forward_enabled": content["Forward"],
                    },
                )

    def send_message(self, message):
        """Sends a message to the figure's canvas manager."""
        logger.debug(f"send_message({message})")
        manager = self.figure.canvas.manager
        if manager is not None:
            manager.handle_json(message)

    def send_json(self, content):
        """Sends a JSON message to the front end."""
        logger.debug(f"send_json: {content}")
        self._enqueue((self._generation, False, content))

    def send_binary(self, blob):
        """Sends a binary message to the front end.

        Receives PNG `bytes` from matplotlib's stock full/diff path, or a
        `(width, height, rgba)` tuple from `FigureManagerFletAgg.refresh_all`
        in raw mode. This method runs synchronously inside `refresh_all()`
        (same stack as `draw()`), which is the last safe moment to copy the
        raw buffer - it aliases the live Agg buffer that the next draw
        mutates in place. `encode_raw_frame` performs that one copy while
        assembling the wire packet.
        """
        if isinstance(blob, tuple):
            blob = ("raw", MatplotlibChartCanvas.encode_raw_frame(*blob))
        self._enqueue((self._generation, True, blob))

    def _enqueue(self, item) -> None:
        """
        Queue an item for the receive loop from any thread.

        Args:
            item: A `(generation, is_binary, content)` message, or `None` to end
                the loop.
        """

        if self._disposed or self._main_loop is None:
            return
        # The event loop may already be closed when the app exits.
        with contextlib.suppress(RuntimeError):
            self._main_loop.call_soon_threadsafe(self._receive_queue.put_nowait, item)

    def _send_resize(self) -> None:
        """
        Resize the figure to the current canvas size.
        """

        self.send_message(
            {"type": "resize", "width": self._width, "height": self._height}
        )

    async def _on_canvas_resize(self, e: MatplotlibChartCanvasResizeEvent):
        """
        Handle canvas resize and initialize backend session on first resize.

        On first call, starts receive loop, registers this engine with figure
        manager, and requests initial image state. On every call, stores current
        dimensions and sends a resize message to backend.

        A size with a width or height below one logical pixel or not finite is
        ignored: Matplotlib truncates each dimension to whole pixels, so it can't
        draw a figure at that size.

        Args:
            e: Canvas resize event.
        """

        logger.debug(f"on_canvas_resize: {e.width}, {e.height}")

        if self._disposed:
            return
        if not all(math.isfinite(v) and v >= 1 for v in (e.width, e.height)):
            logger.debug(
                "Ignoring MatplotlibChart size %s x %s, which can't be drawn.",
                e.width,
                e.height,
            )
            return
        self._width = e.width
        self._height = e.height
        if self._receive_task is None:
            self._main_loop = asyncio.get_running_loop()
            self._receive_task = asyncio.create_task(self._receive_loop())
            self._attach()
        self._send_resize()


@ft.control(
    kw_only=True,
    isolated=True,
)
class MatplotlibChart(ft.GestureDetector):
    """
    Displays a [Matplotlib](https://matplotlib.org/) chart.

    To display a Matplotlib figure with a built-in toolbar UI, use
    :class:`~flet_charts.MatplotlibChartWithToolbar`.

    Warning:
        This control requires the [`matplotlib`](https://matplotlib.org/)
        package, which `flet-charts` doesn't install: add it to your app's
        dependencies.
    """

    figure: Figure = field(metadata={"skip": True})
    """
    Matplotlib figure to draw - an instance of
    [`matplotlib.figure.Figure`](https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.html#matplotlib.figure.Figure).
    """

    on_message: Annotated[
        Optional[ft.EventHandler[MatplotlibChartMessageEvent]],
        ft.ClientPolicy.SERVER_ONLY_EVENT,
    ] = None
    """
    The event is triggered on figure message update.
    """

    on_toolbar_buttons_update: Annotated[
        Optional[ft.EventHandler[MatplotlibChartToolbarButtonsUpdateEvent]],
        ft.ClientPolicy.SERVER_ONLY_EVENT,
    ] = None
    """
    Triggers when toolbar buttons status is updated.
    """

    def init(self):
        _require_matplotlib()
        super().init()
        self._engine: Optional[_MatplotlibChartEngine] = None
        self.on_enter = self._on_enter
        self.on_hover = self._on_hover
        self.on_exit = self._on_exit
        self.on_pan_start = self._pan_start
        self.on_pan_update = self._pan_update
        self.on_pan_end = self._pan_end
        self.on_right_pan_start = self._right_pan_start
        self.on_right_pan_update = self._right_pan_update
        self.on_right_pan_end = self._right_pan_end

    def build(self):
        # A control can be built again, for example when it's moved to another
        # parent or when the client reconnects.
        if self._engine is not None and self._engine.owner is self:
            self._engine.dispose()
        self._use_engine(_MatplotlibChartEngine(self))
        self.content = self._engine.content

    def _use_engine(self, engine: _MatplotlibChartEngine) -> None:
        """
        Make this chart the one `engine` displays.

        Args:
            engine: A new engine, or the engine of the chart this one replaces.
        """

        engine.owner = self
        self._engine = engine
        self.mpl_canvas = engine.mpl_canvas
        self.keyboard_listener = engine.keyboard_listener

    def _migrate_state(self, other: ft.BaseControl):
        super()._migrate_state(other)
        if not isinstance(other, MatplotlibChart) or other._engine is None:
            return

        engine = other._engine
        self._use_engine(engine)
        # This instance can already be frozen, so bypass the property.
        self._values["content"] = engine.content
        self._initialized = True
        # The content now belongs to this chart: it must not be unmounted along
        # with the replaced one.
        _forget_children(other)

        if self.figure is engine.figure and self.figure.stale:
            self.figure.canvas.draw_idle()

    def before_update(self):
        super().before_update()
        if self._engine is not None and self.figure is not self._engine.figure:
            self._engine.set_figure(self.figure)

    def _on_enter(self, e: ft.HoverEvent):
        """
        Notify backend that pointer entered the chart area.

        Args:
            e: Hover event containing local pointer coordinates.
        """

        logger.debug(f"_on_enter: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "figure_enter",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 0,
                "buttons": 0,
                "modifiers": [],
            }
        )

    def _on_hover(self, e: ft.HoverEvent):
        """
        Notify backend about pointer movement over chart area.

        Args:
            e: Hover event containing local pointer coordinates.
        """

        logger.debug(f"_on_hover: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "motion_notify",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 0,
                "buttons": 0,
                "modifiers": [],
            }
        )

    def _on_exit(self, e: ft.HoverEvent):
        """
        Notify backend that pointer left the chart area.

        Args:
            e: Hover event containing local pointer coordinates.
        """

        logger.debug(f"_on_exit: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "figure_leave",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 0,
                "buttons": 0,
                "modifiers": [],
            }
        )

    def _pan_start(self, e: ft.DragStartEvent):
        """
        Start primary-button drag interaction.

        Args:
            e: Drag start event containing local pointer coordinates.
        """

        logger.debug(f"_pan_start: {e.local_position.x}, {e.local_position.y}")
        asyncio.create_task(self.keyboard_listener.focus())
        self.send_message(
            {
                "type": "button_press",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 0,
                "buttons": 1,
                "modifiers": [],
            }
        )

    def _pan_update(self, e: ft.DragUpdateEvent):
        """
        Continue primary-button drag interaction.

        Args:
            e: Drag update event containing local pointer coordinates.
        """

        logger.debug(f"_pan_update: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "motion_notify",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 0,
                "buttons": 1,
                "modifiers": [],
            }
        )

    def _pan_end(self, e: ft.DragEndEvent):
        """
        End primary-button drag interaction.

        Args:
            e: Drag end event containing local pointer coordinates.
        """

        logger.debug(f"_pan_end: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "button_release",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 0,
                "buttons": 0,
                "modifiers": [],
            }
        )

    def _right_pan_start(self, e: ft.PointerEvent):
        """
        Start secondary-button drag interaction.

        Args:
            e: Pointer event containing local pointer coordinates.
        """

        logger.debug(f"_pan_start: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "button_press",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 2,
                "buttons": 2,
                "modifiers": [],
            }
        )

    def _right_pan_update(self, e: ft.PointerEvent):
        """
        Continue secondary-button drag interaction.

        Args:
            e: Pointer event containing local pointer coordinates.
        """

        logger.debug(f"_pan_update: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "motion_notify",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 0,
                "buttons": 2,
                "modifiers": [],
            }
        )

    def _right_pan_end(self, e: ft.PointerEvent):
        """
        End secondary-button drag interaction.

        Args:
            e: Pointer event containing local pointer coordinates.
        """

        logger.debug(f"_pan_end: {e.local_position.x}, {e.local_position.y}")
        self.send_message(
            {
                "type": "button_release",
                "x": e.local_position.x * self._engine.dpr,
                "y": e.local_position.y * self._engine.dpr,
                "button": 2,
                "buttons": 0,
                "modifiers": [],
            }
        )

    def will_unmount(self):
        """
        Called when the control is about to be removed from the page.
        """
        super().will_unmount()
        if self._engine is not None and self._engine.owner is self:
            self._engine.dispose()

    def home(self):
        """
        Resets the view to the original state.
        """
        logger.debug("home)")
        self.send_message({"type": "toolbar_button", "name": "home"})

    def back(self):
        """
        Goes back to the previous view.
        """
        logger.debug("back()")
        self.send_message({"type": "toolbar_button", "name": "back"})

    def forward(self):
        """
        Goes forward to the next view.
        """
        logger.debug("forward)")
        self.send_message({"type": "toolbar_button", "name": "forward"})

    def pan(self):
        """
        Activates the pan tool.
        """
        logger.debug("pan()")
        self.send_message({"type": "toolbar_button", "name": "pan"})

    def zoom(self):
        """
        Activates the zoom tool.
        """
        logger.debug("zoom()")
        self.send_message({"type": "toolbar_button", "name": "zoom"})

    def download(self, format) -> bytes:
        """
        Downloads the current figure in the specified format.
        Args:
            format (str): The format to download the figure in (e.g., 'png',
                'jpg', 'svg', etc.).
        Returns:
            bytes: The figure image in the specified format as a byte array.
        """
        logger.debug(f"Download in format: {format}")
        buff = BytesIO()
        figure = self._engine.figure
        figure.savefig(buff, format=format, dpi=figure.dpi * self._engine.dpr)
        return buff.getvalue()

    @property
    def img_count(self) -> int:
        """
        The sequence number of the next frame, starting at 1.
        """
        return self._engine.img_count if self._engine is not None else 1

    def send_message(self, message):
        """Sends a message to the figure's canvas manager."""
        if self._engine is not None:
            self._engine.send_message(message)
        elif (manager := self.figure.canvas.manager) is not None:
            manager.handle_json(message)

    def send_json(self, content):
        """Sends a JSON message to the front end."""
        if self._engine is not None:
            self._engine.send_json(content)

    def send_binary(self, blob):
        """Sends a binary message to the front end."""
        if self._engine is not None:
            self._engine.send_binary(blob)
