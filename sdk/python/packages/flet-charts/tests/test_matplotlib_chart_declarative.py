"""`MatplotlibChart` and `MatplotlibChartWithToolbar` rendered by components.

Every render of a component creates a new chart instance, which takes over the
place of the previous one. The controls on the client, the connection to the
figure and the frame stream must stay with the chart on screen, and everything
the chart changes at runtime must be changeable although a component rendered
it.

The tests run the charts in a real `Session`, with a connection that encodes
each message as a real one does: encoding is what records the snapshots later
diffs compare with.
"""

import asyncio
import gc
import logging
from contextlib import asynccontextmanager

import matplotlib.pyplot as plt
import msgpack
import pytest

import flet as ft
from flet.controls.base_control import BaseControl
from flet.controls.context import _context_page
from flet.messaging.connection import Connection
from flet.messaging.protocol import MessageAction, configure_encode_object_for_msgpack
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub
from flet_charts.matplotlib_chart import MatplotlibChart
from flet_charts.matplotlib_chart_with_toolbar import MatplotlibChartWithToolbar

CHARTS = [MatplotlibChart, MatplotlibChartWithToolbar]

_encode = configure_encode_object_for_msgpack(BaseControl)


class FakeConnection(Connection):
    def __init__(self):
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.patches = []

    def send_message(self, message):
        packed = msgpack.packb(message.body, default=_encode)
        if message.action == MessageAction.PATCH_CONTROL:
            self.patches.append(msgpack.unpackb(packed, strict_map_key=False))


class App:
    """A component app in a session, with a figure and a state setter."""

    def __init__(self, session, conn):
        self.session = session
        self.conn = conn
        self.state = {}
        self.set_state = None

    async def rerender(self, **state):
        self.conn.patches.clear()
        self.set_state({**self.state, **state})
        self.state.update(state)
        await settle()
        # The replaced chart must not be needed by anything.
        gc.collect()

    def find(self, cls):
        """The instance of `cls` in the current control tree, if any."""
        found = [c for c in list(self.session.index.values()) if type(c) is cls]
        assert len(found) <= 1
        return found[0] if found else None

    def chart(self):
        return self.find(MatplotlibChart)

    async def show(self, width=400, height=300):
        """Report the canvas size, as the client does after laying it out."""
        canvas = self.chart().mpl_canvas
        await self.session.dispatch_event(
            canvas._i, "resize", {"w": width, "h": height}
        )
        await settle()


async def settle():
    for _ in range(20):
        await asyncio.sleep(0)


@asynccontextmanager
async def run_app(body, **initial):
    """Run `body(state)` as the root component of a new session."""
    conn = FakeConnection()
    session = Session(conn)
    token = _context_page.set(session.page)
    app = App(session, conn)
    app.state = dict(initial)
    errors = []
    session.error = errors.append

    @ft.component
    def Root():
        state, set_state = ft.use_state(dict(initial))
        app.set_state = set_state
        return body(state)

    try:
        session.page.media.device_pixel_ratio = 2.0
        session.page.render(Root)
        msgpack.packb(session.get_page_patch(), default=_encode)
        await settle()
        yield app
        assert errors == []
    finally:
        session.close()
        await settle()
        _context_page.reset(token)


@pytest.fixture
def figures():
    created = []

    def create():
        figure, ax = plt.subplots()
        ax.plot([1, 2, 3], [1, 4, 9])
        created.append(figure)
        return figure

    yield create
    for figure in created:
        plt.close(figure)


@pytest.fixture(autouse=True)
def no_logged_errors(caplog):
    """The receive loop logs the errors it survives, so look for them there."""
    with caplog.at_level(logging.ERROR):
        yield
    assert [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR] == []


def sockets(figure):
    return set(figure.canvas.manager.web_sockets)


def spy(monkeypatch, figure):
    """Record the messages sent to a figure's canvas."""
    sent = []
    handle_json = figure.canvas.manager.handle_json

    def record(message):
        sent.append(message["type"])
        handle_json(message)

    monkeypatch.setattr(figure.canvas.manager, "handle_json", record)
    return sent


LAYOUTS = {
    "root": lambda chart: chart,
    "list": lambda chart: [chart],
    "nested": lambda chart: ft.Container(ft.Column([ft.Text("Title"), chart])),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_rerender_keeps_the_displayed_chart(figures, chart_cls, layout):
    figure = figures()

    def body(state):
        return LAYOUTS[layout](chart_cls(figure=figure, expand=True))

    async with run_app(body, n=0) as app:
        await app.show()
        first = app.chart()
        canvas = first.mpl_canvas
        channel = canvas._channel = object()
        engine = first._engine
        previous = app.find(chart_cls)
        assert sockets(figure) == {engine}
        # Release the first instance, which nothing but the app should need.
        del first

        for n in (1, 2, 3):
            await app.rerender(n=n)

            chart = app.chart()
            assert app.find(chart_cls) is not previous
            previous = app.find(chart_cls)
            assert chart.mpl_canvas is canvas
            assert canvas._channel is channel
            assert canvas.page is app.session.page
            assert app.session.index[canvas._i] is canvas
            assert engine.owner is chart
            assert sockets(figure) == {engine}
            # The client gets no updates for a chart that didn't change.
            assert app.conn.patches == []


@pytest.mark.asyncio
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_rerender_redraws_a_changed_figure(figures, monkeypatch, chart_cls):
    figure = figures()

    async with run_app(lambda state: chart_cls(figure=figure), n=0) as app:
        await app.show()
        figure.canvas.draw()
        await settle()
        assert not figure.stale
        sent = spy(monkeypatch, figure)

        await app.rerender(n=1)
        assert sent == []

        figure.axes[0].plot([3, 2, 1])
        await app.rerender(n=2)
        assert "draw" in sent


@pytest.mark.asyncio
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_rerender_with_another_figure(figures, monkeypatch, chart_cls):
    first, second = figures(), figures()
    charts = {"a": first, "b": second}

    async with run_app(
        lambda state: chart_cls(figure=charts[state["figure"]]), figure="a"
    ) as app:
        await app.show(400, 300)
        engine = app.chart()._engine
        canvas = engine.mpl_canvas
        sent = spy(monkeypatch, second)

        await app.rerender(figure="b")

        assert app.chart()._engine is engine
        assert app.chart().figure is second
        assert canvas.page is app.session.page
        assert sockets(first) == set()
        assert sockets(second) == {engine}
        assert "refresh" in sent and "resize" in sent and "draw" in sent
        # The new figure takes the size of the canvas at the device pixel ratio.
        assert second.canvas.get_width_height(physical=True) == (800, 600)

        await app.rerender(figure="a")
        assert sockets(first) == {engine}
        assert sockets(second) == set()


def sent_figure_sizes(patches):
    """The `figure_size` values the patches send, as `(width, height)`."""
    sizes = []
    for message in patches:
        tree, *ops = message["patch"]
        index = None
        stack = [tree]
        while stack:
            node = stack.pop()
            if len(node) > 1:
                for key, child in node[1].items():
                    if key == "figure_size":
                        index = child[0]
                    else:
                        stack.append(child)
        if index is not None:
            values = {op[2]: op[3] for op in ops if op[1] == index}
            sizes.append((values["width"], values["height"]))
    return sizes


@pytest.mark.asyncio
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_rerender_with_another_figure_sends_its_size(figures, chart_cls):
    """
    Each figure switch sends the new figure's initial size, also for a figure
    that was displayed before and has taken the size of the canvas since.
    """

    first, second = figures(), figures()
    first.set_size_inches(6, 3)
    second.set_size_inches(4, 4)
    charts = {"a": first, "b": second}

    async with run_app(
        lambda state: chart_cls(figure=charts[state["figure"]]), figure="a"
    ) as app:
        await app.show(400, 400)

        await app.rerender(figure="b")
        assert sent_figure_sizes(app.conn.patches) == [(400.0, 400.0)]

        await app.rerender(figure="a")
        assert sent_figure_sizes(app.conn.patches) == [(600.0, 300.0)]


@pytest.mark.asyncio
async def test_messages_of_the_previous_figure_are_dropped(figures):
    first, second = figures(), figures()
    charts = {"a": first, "b": second}
    messages = []

    def body(state):
        return MatplotlibChart(
            figure=charts[state["figure"]],
            on_message=lambda e: messages.append(e.message),
        )

    async with run_app(body, figure="a") as app:
        await app.show()
        chart = app.chart()
        chart._engine.send_json({"type": "message", "message": "first"})
        chart._engine.set_figure(second)
        chart._engine.send_json({"type": "message", "message": "second"})
        await settle()
        assert messages == ["second"]


@pytest.mark.asyncio
@pytest.mark.parametrize("rerenders", [0, 2])
async def test_cursor_and_rubberband_can_change(figures, rerenders):
    figure = figures()

    async with run_app(lambda state: MatplotlibChart(figure=figure), n=0) as app:
        await app.show()
        for n in range(rerenders):
            await app.rerender(n=n + 1)
        engine = app.chart()._engine
        app.conn.patches.clear()

        engine.send_json({"type": "cursor", "cursor": "crosshair"})
        engine.send_json({"type": "rubberband", "x0": 2, "y0": 2, "x1": 40, "y1": 60})
        await settle()

        region = app.chart().content
        assert region.mouse_cursor == ft.MouseCursor.PRECISE
        assert engine._rubberband.visible
        assert engine._rubberband.width == 19
        engine.send_json({"type": "cursor", "cursor": "default"})
        await settle()
        # The client doesn't render a gesture detector without a cursor.
        assert region.mouse_cursor == ft.MouseCursor.BASIC
        patched = {patch[0] for patch in map(_body, app.conn.patches)}
        assert {region._i, engine._rubberband._i} <= patched


def _body(patch):
    return list(patch.values()) if isinstance(patch, dict) else patch


@pytest.mark.asyncio
async def test_events_reach_the_handlers_of_the_last_render(figures):
    figure = figures()
    received = []

    def body(state):
        n = state["n"]
        return MatplotlibChart(
            figure=figure,
            on_message=lambda e: received.append((n, e.message, e.control)),
            on_toolbar_buttons_update=lambda e: received.append((n, e.back_enabled)),
        )

    async with run_app(body, n=0) as app:
        await app.show()
        await app.rerender(n=1)
        received.clear()
        engine = app.chart()._engine
        engine.send_json({"type": "message", "message": "hi"})
        engine.send_json({"type": "history_buttons", "Back": True, "Forward": False})
        await settle()
        assert received == [(1, "hi", app.chart()), (1, True)]


@pytest.mark.asyncio
async def test_handler_can_set_state(figures):
    figure = figures()

    @ft.component
    def Hover():
        message, set_message = ft.use_state("")
        return ft.Column(
            [
                ft.Text(message),
                MatplotlibChart(
                    figure=figure, on_message=lambda e: set_message(e.message)
                ),
            ]
        )

    async with run_app(lambda state: Hover()) as app:
        await app.show()
        for text in ("one", "two"):
            app.chart()._engine.send_json({"type": "message", "message": text})
            await settle()
            gc.collect()
            assert app.find(ft.Text).value == text


@pytest.mark.asyncio
async def test_chart_of_an_earlier_render_controls_the_displayed_one(figures):
    figure = figures()
    rendered = []

    def body(state):
        rendered.append(MatplotlibChart(figure=figure))
        return rendered[-1]

    async with run_app(body, n=0) as app:
        await app.show()
        await app.rerender(n=1)
        assert rendered[0] is not rendered[-1]
        rendered[0].pan()
        assert figure.canvas.toolbar.mode == "pan/zoom"
        assert rendered[0].download("png").startswith(b"\x89PNG")


@pytest.mark.asyncio
@pytest.mark.parametrize("rerenders", [0, 2])
async def test_toolbar_buttons(figures, rerenders):
    figure = figures()
    charts = {"a": figure, "b": figures()}

    def body(state):
        return MatplotlibChartWithToolbar(figure=charts[state["figure"]], expand=True)

    async with run_app(body, figure="a", n=0) as app:
        await app.show()
        for n in range(rerenders):
            await app.rerender(n=n + 1)

        def selected():
            toolbar = app.find(MatplotlibChartWithToolbar)
            return toolbar.pan_btn.selected, toolbar.zoom_btn.selected

        async def click(name):
            app.conn.patches.clear()
            button = getattr(app.find(MatplotlibChartWithToolbar), name)
            await app.session.dispatch_event(button._i, "click", None)
            assert app.conn.patches, f"{name} must update the client"

        await click("pan_btn")
        assert selected() == (True, False)
        await click("zoom_btn")
        assert selected() == (False, True)
        assert figure.canvas.toolbar.mode == "zoom rect"
        await click("zoom_btn")
        assert selected() == (False, False)

        toolbar = app.find(MatplotlibChartWithToolbar)
        engine = toolbar.mpl._engine
        engine.send_json({"type": "history_buttons", "Back": True, "Forward": False})
        engine.send_json({"type": "message", "message": "x=1"})
        await settle()
        assert (toolbar.back_btn.disabled, toolbar.fwd_btn.disabled) == (False, True)
        assert toolbar.msg.value == "x=1"

        # Each figure has its own navigation mode.
        await click("pan_btn")
        await app.rerender(figure="b")
        assert selected() == (False, False)
        await app.rerender(figure="a")
        assert selected() == (True, False)


@pytest.mark.asyncio
async def test_toolbar_keeps_its_default_size(figures):
    charts = {"a": figures(), "b": figures()}
    charts["b"].set_size_inches(3, 2)
    sizes = {
        name: (figure.bbox.width, figure.bbox.height) for name, figure in charts.items()
    }

    def body(state):
        return MatplotlibChartWithToolbar(figure=charts[state["figure"]])

    async with run_app(body, figure="a") as app:
        await app.show(400, 300)  # resizes the figure
        for name in ("a", "b", "a", "b"):
            await app.rerender(figure=name)
            chart = app.find(MatplotlibChartWithToolbar)
            assert (chart.width, chart.height) == sizes[name]


@pytest.mark.asyncio
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_changed_properties_are_sent(figures, chart_cls):
    figure = figures()

    def body(state):
        return chart_cls(
            figure=figure,
            expand=True,
            margin=ft.Margin.all(state["margin"]),
            opacity=state["opacity"],
        )

    async with run_app(body, margin=1, opacity=1.0) as app:
        await app.show()
        await app.rerender(margin=5, opacity=0.5)
        assert len(app.conn.patches) == 1
        assert "opacity" in str(app.conn.patches)
        assert "left" in str(app.conn.patches)
        assert app.find(chart_cls).margin.left == 5


@pytest.mark.asyncio
@pytest.mark.parametrize("rerenders", [0, 2])
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_unmount_and_return(figures, chart_cls, rerenders):
    figure = figures()

    def body(state):
        return ft.Column([chart_cls(figure=figure)] if state["shown"] else [])

    async with run_app(body, shown=True, n=0) as app:
        await app.show()
        for n in range(rerenders):
            await app.rerender(n=n + 1)
        engine = app.chart()._engine
        task = engine._receive_task

        await app.rerender(shown=False)
        assert sockets(figure) == set()
        assert task.done() and task.exception() is None

        await app.rerender(shown=True)
        await app.show()
        assert app.chart()._engine is not engine
        assert sockets(figure) == {app.chart()._engine}
        assert app.chart().mpl_canvas.page is app.session.page


@pytest.mark.asyncio
async def test_handler_can_remove_the_chart(figures):
    figure = figures()
    finished = []

    @ft.component
    def Removable():
        shown, set_shown = ft.use_state(True)

        async def remove(e):
            set_shown(False)
            await settle()  # the chart is unmounted while its handler runs
            finished.append(e.message)

        chart = MatplotlibChart(figure=figure, on_message=remove)
        return ft.Column([chart] if shown else [])

    async with run_app(lambda state: Removable()) as app:
        await app.show()
        engine = app.chart()._engine
        engine.send_json({"type": "message", "message": "bye"})
        await settle()
        await settle()
        assert finished == ["bye"]
        assert app.chart() is None
        assert sockets(figure) == set()
        assert engine._receive_task.done()


@pytest.mark.asyncio
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_reconnect_rebuilds_the_chart(figures, chart_cls):
    figure = figures()

    async with run_app(lambda state: chart_cls(figure=figure), n=0) as app:
        await app.show()
        await app.rerender(n=1)
        engine = app.chart()._engine
        task = engine._receive_task

        # A client that reconnects gets the whole page again.
        msgpack.packb(app.session.get_page_patch(), default=_encode)
        await settle()
        gc.collect()

        assert task.done()
        assert sockets(figure) == set()
        charts = [c for c in app.session.index.values() if type(c) is MatplotlibChart]
        live = [c for c in charts if not c._engine._disposed]
        assert len(live) == 1
        await app.session.dispatch_event(
            live[0].mpl_canvas._i, "resize", {"w": 400, "h": 300}
        )
        await settle()
        assert sockets(figure) == {live[0]._engine}


@pytest.mark.asyncio
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_chart_in_a_dialog(figures, chart_cls):
    figure = figures()

    def body(state):
        ft.use_dialog(
            ft.AlertDialog(
                title=ft.Text(str(state["n"])),
                content=ft.Container(chart_cls(figure=figure)),
            )
            if state["open"]
            else None
        )
        return ft.Text("page")

    async with run_app(body, n=0, open=True) as app:
        await app.show()
        engine = app.chart()._engine
        canvas = engine.mpl_canvas
        for n in (1, 2):
            await app.rerender(n=n)
            assert app.chart()._engine is engine
            assert app.session.index[canvas._i] is canvas
            assert canvas.page is app.session.page
            assert sockets(figure) == {engine}

        engine.send_json({"type": "cursor", "cursor": "move"})
        await settle()
        assert engine.content.mouse_cursor == ft.MouseCursor.MOVE


@pytest.mark.asyncio
@pytest.mark.parametrize("chart_cls", CHARTS)
async def test_imperative_figure_change(figures, chart_cls):
    """Outside components, a chart follows its `figure` on update."""
    first, second = figures(), figures()

    conn = FakeConnection()
    session = Session(conn)
    token = _context_page.set(session.page)
    try:
        session.page.media.device_pixel_ratio = 2.0
        chart = chart_cls(figure=first)
        session.page.add(chart)
        msgpack.packb(session.get_page_patch(), default=_encode)
        app = App(session, conn)
        await app.show()
        engine = app.chart()._engine
        assert sockets(first) == {engine}
        chart.figure = second
        chart.update()
        assert sockets(first) == set()
        assert sockets(second) == {engine}
        session.page.controls.clear()
        session.page.update()
        assert sockets(second) == set()
    finally:
        session.close()
        await settle()
        _context_page.reset(token)


class TestFigureSwitchFromAWorkerThread:
    """A chart whose figure is switched from a worker thread."""

    @pytest.mark.asyncio
    async def test_switch_is_sent_from_the_event_loop(self, figures):
        """
        Switching the figure and updating the chart in a worker thread schedules
        the canvas update on the event loop, which asyncio's debug mode checks.
        """
        first, second = figures(), figures()
        loop = asyncio.get_running_loop()
        debug = loop.get_debug()
        conn = FakeConnection()
        session = Session(conn)
        token = _context_page.set(session.page)
        try:
            session.page.media.device_pixel_ratio = 2.0
            chart = MatplotlibChart(figure=first)
            session.page.add(chart)
            msgpack.packb(session.get_page_patch(), default=_encode)
            app = App(session, conn)
            await app.show()
            engine = chart._engine
            loop.set_debug(True)

            def switch():
                chart.figure = second
                chart.update()

            await asyncio.to_thread(switch)
            await settle()
            assert sockets(second) == {engine}
        finally:
            loop.set_debug(debug)
            session.close()
            await settle()
            _context_page.reset(token)


class TestSizeBelowOnePixel:
    """A canvas reported less than one logical pixel wide or high."""

    @pytest.mark.asyncio
    async def test_is_ignored_until_a_size_that_can_be_drawn(self, figures):
        """
        Matplotlib truncates each dimension to whole pixels, so a size below one
        pixel is ignored, and the next size the client reports is drawn.
        """
        figure = figures()
        async with run_app(lambda state: MatplotlibChart(figure=figure)) as app:
            await app.show(1, 0.5)
            engine = app.chart()._engine
            assert (engine._width, engine._height) == (0, 0)
            await app.show(400, 300)
            assert (engine._width, engine._height) == (400, 300)
            assert app.chart().download("png").startswith(b"\x89PNG")
