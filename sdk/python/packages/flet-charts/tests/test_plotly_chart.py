"""`PlotlyChart` exports a figure to SVG only when the figure or the export changes.

The export goes through kaleido and takes about a second, so a declarative app
that exported the chart again on every render lagged on each unrelated state
change. The tests replace `Figure.to_image` with a stub that counts its calls,
so they need `plotly` but not `kaleido`.
"""

import asyncio
from dataclasses import dataclass, field

import pytest

import flet as ft
from flet.controls.context import _context_page
from flet.messaging.connection import Connection
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub

go = pytest.importorskip("plotly.graph_objects")
pio = pytest.importorskip("plotly.io")

import flet_charts as fch  # noqa: E402


class _Connection(Connection):
    """A connection that drops the messages sent to the client."""

    def __init__(self):
        """Creates the connection with its own pubsub hub."""
        super().__init__()
        self.pubsubhub = PubSubHub()

    def send_message(self, message):
        """Drops `message`."""


@pytest.fixture
def exports(monkeypatch):
    """Counts `Figure.to_image` calls, which return an SVG naming its bar count.

    The SVG is as wide as `plotly.io.defaults.default_width`, which starts at
    700.
    """
    calls = []
    monkeypatch.setattr(pio.defaults, "default_width", 700)

    def to_image(self, *args, **kwargs):
        """Returns a small SVG instead of exporting the figure."""
        bars = len(self.data[0].y)
        calls.append(bars)
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{pio.defaults.default_width}" height="100" '
            f'data-bars="{bars}"></svg>'
        ).encode()

    monkeypatch.setattr(go.Figure, "to_image", to_image)
    return calls


@ft.observable
@dataclass
class _State:
    """The app's state: a counter the chart doesn't use, and the chart's values."""

    clicks: int = 0
    values: list[int] = field(default_factory=lambda: [1, 2, 3])

    def click(self):
        """Counts a click, which re-renders the app but not the figure's data."""
        self.clicks += 1

    def add_value(self):
        """Adds a bar to the figure."""
        self.values = [*self.values, len(self.values) + 1]


@ft.component
def _App():
    """Shows the click count, two buttons and a bar chart of the values."""
    state, _ = ft.use_state(_State())
    figure = go.Figure(go.Bar(y=list(state.values)))
    return ft.Column(
        [
            ft.Text(f"clicks: {state.clicks}"),
            ft.FilledButton("click", on_click=state.click),
            ft.FilledButton("add", on_click=state.add_value),
            fch.PlotlyChart(figure=figure),
        ]
    )


async def _flush():
    """Lets the session's scheduled updates run."""
    for _ in range(10):
        await asyncio.sleep(0)


async def _run(steps) -> str:
    """Renders `_App`, runs `steps` and returns the SVG the chart shows.

    A step is the label of a button to click, or a function to call.
    """
    session = Session(_Connection())
    token = _context_page.set(session.page)
    try:
        session.page.render(_App)
        session.get_page_patch()
        await _flush()
        for step in steps:
            if callable(step):
                step()
            else:
                button = next(
                    c
                    for c in session.index.values()
                    if isinstance(c, ft.FilledButton) and c.content == step
                )
                await session.dispatch_event(button._i, "click", None)
            await _flush()
        chart = next(
            c for c in session.index.values() if isinstance(c, fch.PlotlyChart)
        )
        return chart.content.src
    finally:
        session.close()
        await _flush()
        _context_page.reset(token)


@pytest.mark.asyncio
class TestPlotlyChartExport:
    """A chart rendered by a component exports its figure only when it changes."""

    async def test_unrelated_state_change_does_not_export_again(self, exports):
        """Re-rendering the component with an identical figure exports nothing."""
        await _run(["click", "click", "click"])

        assert exports == [3]

    async def test_changed_figure_is_exported_and_shown(self, exports):
        """A figure with another bar is exported, and the chart shows the new SVG."""
        svg = await _run(["click", "add", "click"])

        assert exports == [3, 4]
        assert 'data-bars="4"' in svg

    async def test_changed_export_default_exports_the_figure_again(
        self, exports, monkeypatch
    ):
        """Changing `plotly.io.defaults.default_width` exports an unchanged figure."""
        svg = await _run(
            [lambda: monkeypatch.setattr(pio.defaults, "default_width", 900), "click"]
        )

        assert exports == [3, 3]
        assert 'width="900"' in svg

    @pytest.mark.skipif(
        not hasattr(pio.defaults, "headers"),
        reason="this plotly version sends no HTTP headers through kaleido",
    )
    async def test_changed_export_headers_export_the_figure_again(
        self, exports, monkeypatch
    ):
        """Changing `plotly.io.defaults.headers`, which kaleido sends with remote
        requests such as map tiles, exports an unchanged figure again."""
        await _run(
            [
                lambda: monkeypatch.setattr(
                    pio.defaults, "headers", {"Accept-Language": "fr"}
                ),
                "click",
            ]
        )

        assert exports == [3, 3]
