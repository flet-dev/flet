import re
import xml.etree.ElementTree as ET
from dataclasses import field
from typing import Any, Optional

import flet as ft
from flet.utils import sha1

_PLOTLY_IMPORT_ERROR: Optional[Exception] = None

try:
    import plotly.io as pio
    from plotly.graph_objects import Figure
except Exception as e:  # pragma: no cover - depends on optional dependency
    pio = None  # type: ignore[assignment]
    Figure = Any  # type: ignore[assignment]
    _PLOTLY_IMPORT_ERROR = e

__all__ = ["PlotlyChart"]

_EXPORT_DEFAULTS = (
    "default_width",
    "default_height",
    "default_scale",
    "plotlyjs",
    "mathjax",
    "topojson",
    "headers",
)
"""Names of the `plotly.io` defaults that change a figure's SVG export."""


def _require_plotly() -> None:
    """
    Ensure plotly dependency is available.

    Raises:
        ModuleNotFoundError: If `plotly` is not installed, or is installed but
            could not be imported.
    """

    if _PLOTLY_IMPORT_ERROR is not None:
        raise ModuleNotFoundError(
            'PlotlyChart requires the "plotly" Python package, which could not '
            f"be imported: {_PLOTLY_IMPORT_ERROR!r}"
        ) from _PLOTLY_IMPORT_ERROR


def _export_defaults() -> tuple[Any, ...]:
    """
    Read the `plotly.io` defaults that apply when exporting a figure to SVG.

    The defaults are read from `plotly.io.defaults`, or from
    `plotly.io.kaleido.scope` on plotly versions that don't have it. A default
    that the installed plotly version doesn't have is read as `None`.

    Returns:
        The values of the defaults named in `_EXPORT_DEFAULTS`, in that order.
    """
    defaults = getattr(pio, "defaults", None)
    if defaults is None:
        defaults = getattr(getattr(pio, "kaleido", None), "scope", None)
    return tuple(getattr(defaults, name, None) for name in _EXPORT_DEFAULTS)


def _figure_key(figure: Figure) -> str:
    """
    Compute a key identifying the SVG export of a Plotly figure.

    The export depends on the figure and on `plotly.io` defaults such as
    `plotly.io.defaults.default_width`, or the HTTP headers kaleido sends when it
    loads remote images and map tiles, so the key covers both: changing either
    one exports the figure again.

    Args:
        figure: Figure to identify.

    Returns:
        SHA-1 digest of the export defaults and the figure's JSON representation.
    """
    return sha1(repr(_export_defaults()) + figure.to_json())


def _render_svg(key: str, figure: Figure) -> tuple[str, str, float]:
    """
    Render a Plotly figure to SVG.

    Args:
        key: Export key of `figure`, as returned by `_figure_key()`.
        figure: Figure to render.

    Returns:
        A `(key, svg, aspect_ratio)` tuple, where `aspect_ratio` is the
            width-to-height ratio of the rendered SVG.
    """
    svg = figure.to_image(format="svg").decode("utf-8")
    root = ET.fromstring(svg)
    w = float(re.findall(r"\d+", root.attrib["width"])[0])
    h = float(re.findall(r"\d+", root.attrib["height"])[0])
    return key, svg, w / h


@ft.control(kw_only=True)
class PlotlyChart(ft.Container):
    """
    Displays a [Plotly](https://plotly.com/python/) chart.

    Warning:
        This control requires the [`plotly`](https://plotly.com/python/) and
        [`kaleido`](https://github.com/plotly/Kaleido) Python
        packages to be installed.

        See this [installation guide](index.md#installation) for more information.

    ```python
    import plotly.express as px

    data_canada = px.data.gapminder().query("country == 'Canada'")
    fig = px.bar(data_canada, x="year", y="pop")
    fch.PlotlyChart(figure=fig, expand=True)
    ```

    """

    figure: Figure = field(metadata={"skip": True})
    """
    Plotly figure to draw.

    The value is an instance of [`plotly.graph_objects.Figure`](https://plotly.com/python-api-reference/generated/plotly.graph_objects.Figure.html).
    """

    original_size: bool = False
    """
    Whether to display this chart in original size.

    Set to `False` for it to fit it's configured bounds.
    """

    def init(self):
        _require_plotly()
        self.alignment = ft.Alignment.CENTER
        self.__img = ft.Image(src="", fit=ft.BoxFit.FILL)
        self.content = self.__img
        self.__render: Optional[tuple[str, str, float]] = None
        """The `(key, svg, aspect_ratio)` render shown by this chart, if any."""

    def _migrate_state(self, other: ft.BaseControl):
        """
        Reuse the last render of the chart this one replaces.

        Exporting a figure through kaleido takes about a second, and declarative
        re-renders replace the chart with a new instance, so carrying the render
        over keeps an unchanged figure from being exported again.
        """
        super()._migrate_state(other)
        if isinstance(other, PlotlyChart):
            self.__render = other.__render

    def before_update(self):
        super().before_update()
        if self.figure is not None:
            key = _figure_key(self.figure)
            if self.__render is None or self.__render[0] != key:
                self.__render = _render_svg(key, self.figure)
            _, svg, aspect_ratio = self.__render

            if not self.original_size:
                self.__img.aspect_ratio = aspect_ratio
            self.__img.src = svg
