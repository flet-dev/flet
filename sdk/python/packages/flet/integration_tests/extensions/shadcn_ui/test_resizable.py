import asyncio

import pytest

import flet as ft
import flet.testing as ftt

shad = pytest.importorskip("flet_shadcn_ui")


async def _wait_for(flet_app: ftt.FletTestApp, condition, timeout: float = 5.0):
    """Pumps frames until `condition()` holds, as events reach Python later."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not condition() and loop.time() < deadline:
        await flet_app.tester.pump(duration=ft.Duration(milliseconds=100))
        await asyncio.sleep(0.05)

    return condition()


async def _show(flet_app: ftt.FletTestApp, control: ft.Control):
    """Shows `control` alone on the shared page, removing what earlier tests
    added."""
    flet_app.page.clean()
    flet_app.page.add(control)
    await flet_app.tester.pump_and_settle()


def _measured_panel(size: float, widths: dict, index: int) -> "shad.ResizablePanel":
    """Returns a panel whose content reports its width into `widths[index]`."""

    def on_size_change(e: ft.LayoutSizeChangeEvent):
        """Stores the content's width as the client lays it out."""
        widths[index] = e.width

    return shad.ResizablePanel(
        size=size,
        content=ft.Container(
            alignment=ft.Alignment.CENTER,
            size_change_interval=0,
            on_size_change=on_size_change,
        ),
    )


def _group(widths: dict, sizes: list, **kwargs) -> "shad.ResizablePanelGroup":
    """Returns a 400-px-wide group of measured panels with a grip on the divider."""
    return shad.ResizablePanelGroup(
        width=400,
        height=100,
        show_handle=True,
        panels=[_measured_panel(s, widths, i) for i, s in enumerate(sizes)],
        **kwargs,
    )


def _has_share(widths: dict, index: int, expected: float, panels: int = 2) -> bool:
    """Whether all panels have reported a width and panel `index` takes about
    `expected` of the total."""
    total = sum(widths.values())
    if len(widths) != panels or total == 0:
        return False
    return abs(widths[index] / total - expected) <= 0.02


@pytest.mark.asyncio(loop_scope="module")
async def test_resizable_vertical(flet_app: ftt.FletTestApp, request):
    """A vertical group with a grip and a custom divider color."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        shad.ResizablePanelGroup(
            width=200,
            height=160,
            vertical=True,
            show_handle=True,
            divider_color=ft.Colors.RED,
            panels=[
                shad.ResizablePanel(size=0.25, content=ft.Text("Top")),
                shad.ResizablePanel(size=0.75, content=ft.Text("Bottom")),
            ],
        ),
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_resizable_in_intrinsic_width_column(flet_app: ftt.FletTestApp):
    """A group with a fixed width lays out inside an intrinsic-width column."""
    await _show(
        flet_app,
        ft.Column(
            intrinsic_width=True,
            controls=[
                ft.Text("Intrinsic resizable"),
                shad.ResizablePanelGroup(
                    width=200,
                    height=80,
                    panels=[
                        shad.ResizablePanel(size=0.5, content=ft.Text("L")),
                        shad.ResizablePanel(size=0.5, content=ft.Text("R")),
                    ],
                ),
            ],
        ),
    )

    assert (await flet_app.tester.find_by_text("R")).count == 1


@pytest.mark.asyncio(loop_scope="module")
async def test_panel_content_updates(flet_app: ftt.FletTestApp):
    """Replacing a panel's `content` shows the new content."""
    group = shad.ResizablePanelGroup(
        width=400,
        height=100,
        panels=[
            shad.ResizablePanel(size=0.5, content=ft.Text("One")),
            shad.ResizablePanel(size=0.5, content=ft.Text("Two")),
        ],
    )
    await _show(flet_app, group)

    group.panels[0].content = ft.Text("Three")
    group.update()
    await flet_app.tester.pump_and_settle()

    assert (await flet_app.tester.find_by_text("Three")).count == 1


@pytest.mark.asyncio(loop_scope="module")
async def test_app_sets_sizes(flet_app: ftt.FletTestApp):
    """The client shows `size`, and moves the panels when the app changes it."""
    widths = {}
    group = _group(widths, [0.8, 0.2])
    await _show(flet_app, group)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.8)), widths

    group.panels[0].size = 0.5
    group.panels[1].size = 0.5
    group.update()
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.5)), widths


@pytest.mark.asyncio(loop_scope="module")
async def test_drag_writes_back(flet_app: ftt.FletTestApp):
    """A drag writes the new sizes back to Python and fires `on_resize` once."""
    widths, events = {}, []
    group = _group(widths, [0.5, 0.5], on_resize=lambda e: events.append(e.sizes))
    await _show(flet_app, group)

    grip = await flet_app.tester.find_by_icon(shad.LucideIcons.GRIP_VERTICAL)
    await flet_app.tester.drag(grip, ft.Offset(-120, 0))
    await flet_app.tester.pump_and_settle()

    assert await _wait_for(flet_app, lambda: len(events) == 1), events
    await asyncio.sleep(0.3)
    assert len(events) == 1, events
    left, right = group.panels[0].size, group.panels[1].size
    # The tester's drag spends its first 20 px (Flutter's drag slop) before the
    # drag starts, so the divider moves 100 px, 0.25 of the group's 400 px.
    assert left == pytest.approx(0.25, abs=0.03)
    assert left + right == pytest.approx(1)
    assert events[0] == pytest.approx([left, right])


@pytest.mark.asyncio(loop_scope="module")
async def test_set_after_drag(flet_app: ftt.FletTestApp):
    """Setting the sizes the panels started with moves them back after a drag."""
    widths = {}
    group = _group(widths, [0.8, 0.2])
    await _show(flet_app, group)

    grip = await flet_app.tester.find_by_icon(shad.LucideIcons.GRIP_VERTICAL)
    await flet_app.tester.drag(grip, ft.Offset(-120, 0))
    await flet_app.tester.pump_and_settle()
    # 100 px of the drag counts (see test_drag_writes_back): 0.8 - 0.25 = 0.55.
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.55)), widths

    group.panels[0].size = 0.8
    group.panels[1].size = 0.2
    group.update()
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.8)), widths


@pytest.mark.asyncio(loop_scope="module")
async def test_double_tap_resets_to_app_sizes(flet_app: ftt.FletTestApp):
    """Double-tapping the divider returns to the sizes the app last set."""
    widths, events = {}, []
    group = _group(widths, [0.8, 0.2], on_resize=lambda e: events.append(e.sizes))
    await _show(flet_app, group)

    group.panels[0].size = 0.5
    group.panels[1].size = 0.5
    group.update()
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.5)), widths

    tester = flet_app.tester
    await tester.drag(
        await tester.find_by_icon(shad.LucideIcons.GRIP_VERTICAL), ft.Offset(-120, 0)
    )
    await tester.pump_and_settle()
    assert await _wait_for(flet_app, lambda: len(events) == 1), events
    assert group.panels[0].size == pytest.approx(0.25, abs=0.03)

    # The grip moved with the drag, so it is found again.
    await tester.mouse_double_click(
        await tester.find_by_icon(shad.LucideIcons.GRIP_VERTICAL)
    )
    await tester.pump_and_settle()
    assert await _wait_for(flet_app, lambda: len(events) == 2), events
    assert group.panels[0].size == pytest.approx(0.5, abs=0.01)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.5)), widths


@pytest.mark.asyncio(loop_scope="module")
async def test_change_panel_count(flet_app: ftt.FletTestApp):
    """A new list of panels, longer or shorter, shows the sizes they declare."""
    widths = {}
    group = _group(widths, [0.5, 0.5])
    await _show(flet_app, group)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.5)), widths

    three = {}
    group.panels = [_measured_panel(s, three, i) for i, s in enumerate([0.2, 0.3, 0.5])]
    group.update()
    assert await _wait_for(
        flet_app,
        lambda: _has_share(three, 0, 0.2, panels=3)
        and _has_share(three, 1, 0.3, panels=3),
    ), three

    two = {}
    group.panels = [_measured_panel(s, two, i) for i, s in enumerate([0.7, 0.3])]
    group.update()
    assert await _wait_for(flet_app, lambda: _has_share(two, 0, 0.7)), two


def _group_with_control_in_panel(widths, events, control):
    """Returns a 0.8/0.2 group whose left panel holds `control` and reports widths."""
    group = _group(widths, [0.8, 0.2], on_resize=lambda e: events.append(e.sizes))
    group.panels[0].content.content = control
    return group


def _set_half(group):
    """Sets both panels of `group` to 0.5."""
    group.panels[0].size = 0.5
    group.panels[1].size = 0.5
    group.update()


@pytest.mark.asyncio(loop_scope="module")
async def test_button_in_panel_sets_sizes(flet_app: ftt.FletTestApp):
    """A button inside a panel can set the sizes; no `on_resize` fires."""
    widths, events = {}, []
    group = None
    button = ft.Button("Half", on_click=lambda: _set_half(group))
    group = _group_with_control_in_panel(widths, events, button)
    await _show(flet_app, group)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.8)), widths

    await flet_app.tester.tap(await flet_app.tester.find_by_text("Half"))
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.5)), widths
    await asyncio.sleep(0.5)
    await flet_app.tester.pump_and_settle()
    assert events == []
    assert (group.panels[0].size, group.panels[1].size) == (0.5, 0.5)


@pytest.mark.asyncio(loop_scope="module")
async def test_set_sizes_while_pointer_held(flet_app: ftt.FletTestApp):
    """Sizes set while a press is held in a panel apply; no `on_resize` fires."""
    widths, events = {}, []
    group = None
    detector = ft.GestureDetector(
        on_long_press_start=lambda: _set_half(group),
        content=ft.Text("Hold"),
    )
    group = _group_with_control_in_panel(widths, events, detector)
    await _show(flet_app, group)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.8)), widths

    await flet_app.tester.long_press(await flet_app.tester.find_by_text("Hold"))
    await asyncio.sleep(0.5)
    await flet_app.tester.pump_and_settle()
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.5)), (
        widths,
        events,
    )
    assert events == []
    assert (group.panels[0].size, group.panels[1].size) == (0.5, 0.5)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.asyncio(loop_scope="module")
async def test_default_size_still_renders(flet_app: ftt.FletTestApp):
    """Panels that only set the deprecated `default_size` show those sizes."""
    widths = {}
    group = _group(widths, [0.8, 0.2])
    for panel, size in zip(group.panels, [0.8, 0.2]):
        panel.size = None
        panel.default_size = size
    await _show(flet_app, group)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.8)), widths
    assert group.panels[0].size is None


@pytest.mark.asyncio(loop_scope="module")
async def test_app_sets_sizes_without_on_resize(flet_app: ftt.FletTestApp):
    """Setting sizes from the app moves the panels without firing `on_resize`."""
    widths, events = {}, []
    group = _group(widths, [0.8, 0.2], on_resize=lambda e: events.append(e.sizes))
    await _show(flet_app, group)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.8)), widths
    _set_half(group)
    assert await _wait_for(flet_app, lambda: _has_share(widths, 0, 0.5)), widths
    await asyncio.sleep(0.5)
    assert events == []
