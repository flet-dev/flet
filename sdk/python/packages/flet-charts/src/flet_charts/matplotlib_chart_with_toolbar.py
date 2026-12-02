import weakref
from dataclasses import field
from typing import Any, Optional

import flet as ft
import flet_charts
from flet_charts.matplotlib_chart import _forget_children

_MATPLOTLIB_IMPORT_ERROR: Optional[Exception] = None

try:
    from matplotlib.figure import Figure  # type: ignore
except Exception as e:  # pragma: no cover - depends on optional dependency
    Figure = Any  # type: ignore[assignment]
    _MATPLOTLIB_IMPORT_ERROR = e

_download_formats = [
    "eps",
    "jpeg",
    "pgf",
    "pdf",
    "png",
    "ps",
    "raw",
    "svg",
    "tif",
    "webp",
]


# Initial size of each displayed figure, in logical pixels. A figure takes the
# size of its canvas once displayed, so its initial size can't be read later.
_figure_sizes: weakref.WeakKeyDictionary[Figure, tuple[float, float]] = (
    weakref.WeakKeyDictionary()
)


def _initial_size(figure: Figure) -> tuple[float, float]:
    """
    Get the size a figure had when it was first displayed with a toolbar.

    Args:
        figure: A Matplotlib figure.

    Returns:
        Its width and height in logical pixels.
    """

    size = _figure_sizes.get(figure)
    if size is None:
        dpr = getattr(figure.canvas, "device_pixel_ratio", 1)
        size = (figure.bbox.width / dpr, figure.bbox.height / dpr)
        _figure_sizes[figure] = size
    return size


def _require_matplotlib() -> None:
    """
    Ensure matplotlib dependency is available.

    Raises:
        ModuleNotFoundError: If `matplotlib` is not installed, or is installed
            but could not be imported.
    """

    if _MATPLOTLIB_IMPORT_ERROR is not None:
        raise ModuleNotFoundError(
            'MatplotlibChartWithToolbar requires the "matplotlib" Python package, '
            f"which could not be imported: {_MATPLOTLIB_IMPORT_ERROR!r}"
        ) from _MATPLOTLIB_IMPORT_ERROR


@ft.control(kw_only=True, isolated=True)
class MatplotlibChartWithToolbar(ft.Column):
    """
    Composite control that combines a `MatplotlibChart` with a ready-made toolbar UI.

    Warning:
        This control requires the [`matplotlib`](https://matplotlib.org/)
        Python package to be installed.

        See this [installation guide](index.md#installation) for more information.
    """

    figure: Figure = field(metadata={"skip": True})
    """
    Matplotlib figure to draw - an instance of
    [`matplotlib.figure.Figure`](https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.html#matplotlib.figure.Figure).
    """  # noqa: E501

    def init(self):
        super().init()
        self.mpl: Optional[flet_charts.MatplotlibChart] = None

    def build(self):
        _require_matplotlib()
        if self.mpl is not None:
            # Built again, for example after the client reconnects.
            self.mpl.will_unmount()
        self.mpl = flet_charts.MatplotlibChart(
            figure=self.figure,
            expand=True,
            on_message=self.on_message,
            on_toolbar_buttons_update=self.on_toolbar_update,
        )
        self.home_btn = ft.IconButton(ft.Icons.HOME, on_click=lambda: self.mpl.home())
        self.back_btn = ft.IconButton(
            ft.Icons.ARROW_BACK_ROUNDED, on_click=lambda: self.mpl.back()
        )
        self.fwd_btn = ft.IconButton(
            ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda: self.mpl.forward()
        )
        self.pan_btn = ft.IconButton(
            ft.Icons.OPEN_WITH,
            selected_icon=ft.Icons.OPEN_WITH,
            selected_icon_color=ft.Colors.AMBER_800,
            on_click=self.pan_click,
        )
        self.zoom_btn = ft.IconButton(
            ft.Icons.ZOOM_IN,
            selected_icon=ft.Icons.ZOOM_IN,
            selected_icon_color=ft.Colors.AMBER_800,
            on_click=self.zoom_click,
        )
        self.download_btn = ft.IconButton(
            ft.Icons.DOWNLOAD, on_click=self.download_click
        )
        self.download_fmt = ft.Dropdown(
            value="png",
            options=[ft.DropdownOption(fmt) for fmt in _download_formats],
        )
        self.msg = ft.Text()
        self._toolbar = ft.Row(
            wrap=True,
            controls=[
                self.home_btn,
                self.back_btn,
                self.fwd_btn,
                self.pan_btn,
                self.zoom_btn,
                self.download_btn,
                self.download_fmt,
                self.msg,
            ],
        )
        self.controls = [self._toolbar, self.mpl]
        width, height = _initial_size(self.figure)
        if not self.expand:
            if not self.height:
                self.height = height
            if not self.width:
                self.width = width

    def _migrate_state(self, other: ft.BaseControl):
        super()._migrate_state(other)
        if not isinstance(other, MatplotlibChartWithToolbar) or other.mpl is None:
            return

        for name in (
            "mpl",
            "home_btn",
            "back_btn",
            "fwd_btn",
            "pan_btn",
            "zoom_btn",
            "download_btn",
            "download_fmt",
            "msg",
            "_toolbar",
            "controls",
        ):
            setattr(self, name, getattr(other, name))
        self._initialized = True
        # The controls now belong to this chart: they must not be unmounted
        # along with the replaced one.
        _forget_children(other)

        width, height = _initial_size(self.figure)
        if not self.expand:
            # This instance can already be frozen, so bypass the properties.
            if not self.height:
                self._values["height"] = height
            if not self.width:
                self._values["width"] = width

        if self.figure is self.mpl.figure and self.figure.stale:
            self.figure.canvas.draw_idle()

    def before_update(self):
        super().before_update()
        if self.mpl is not None and self.figure is not self.mpl.figure:
            self.mpl.figure = self.figure
            self.mpl.before_update()

    def on_message(self, e: flet_charts.MatplotlibChartMessageEvent):
        """
        Show status text produced by the underlying chart toolbar backend.

        Args:
            e: Message event emitted by :class:`~flet_charts.MatplotlibChart`.
        """

        self.msg.value = e.message
        self.msg.update()

    def on_toolbar_update(
        self, e: flet_charts.MatplotlibChartToolbarButtonsUpdateEvent
    ):
        """
        Synchronize back/forward button enabled state with chart history.

        Args:
            e: Toolbar state update event from
                :class:`~flet_charts.MatplotlibChart`.
        """

        self.back_btn.disabled = not e.back_enabled
        self.fwd_btn.disabled = not e.forward_enabled
        self._update_toolbar()

    def pan_click(self):
        """
        Toggle pan mode and ensure zoom mode is turned off.
        """

        self.mpl.pan()
        self._update_toolbar()

    def zoom_click(self):
        """
        Toggle zoom mode and ensure pan mode is turned off.
        """

        self.mpl.zoom()
        self._update_toolbar()

    def _update_toolbar(self):
        """
        Show the figure's current navigation mode and update the toolbar.
        """

        mode = self.mpl.figure.canvas.toolbar.mode
        self.pan_btn.selected = mode == "pan/zoom"
        self.zoom_btn.selected = mode == "zoom rect"
        self._toolbar.update()

    async def download_click(self):
        """
        Export the figure in the selected format and prompt user to save it.
        """

        fmt = self.download_fmt.value
        buffer = self.mpl.download(fmt)
        title = self.mpl.figure.canvas.manager.get_window_title()
        await ft.FilePicker().save_file(file_name=f"{title}.{fmt}", src_bytes=buffer)
