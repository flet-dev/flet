import pytest
import pytest_asyncio

import flet as ft
import flet.testing as ftt


# Create a new flet_app instance for each test method
@pytest_asyncio.fixture(scope="function", autouse=True)
def flet_app(flet_app_function):
    return flet_app_function


@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app: ftt.FletTestApp, request):
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.SegmentedButton(
            selected=["1"],
            segments=[
                ft.Segment(
                    value="1",
                    label="1",
                    icon=ft.Icons.LOOKS_ONE,
                ),
                ft.Segment(
                    value="2",
                    label=ft.Text("2"),
                    icon=ft.Icon(ft.Icons.LOOKS_TWO),
                ),
                ft.Segment(
                    value="3",
                    label=ft.Text("3"),
                ),
                ft.Segment(
                    value="4",
                    icon=ft.Icons.LOOKS_4,
                ),
            ],
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_theme(flet_app: ftt.FletTestApp):
    flet_app.page.theme = ft.Theme(
        segmented_button_theme=ft.SegmentedButtonTheme(
            selected_icon=ft.Icons.HOME,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.BLUE, shape=ft.BeveledRectangleBorder()
            ),
        )
    )
    flet_app.page.enable_screenshots = True
    flet_app.resize_page(400, 600)

    scr_1 = ft.Screenshot(
        ft.SegmentedButton(
            selected=["1"],
            segments=[
                ft.Segment(
                    value="1",
                    label="1",
                    icon=ft.Icons.LOOKS_ONE,
                ),
                ft.Segment(
                    value="2",
                    label=ft.Text("2"),
                    icon=ft.Icon(ft.Icons.LOOKS_TWO),
                ),
                ft.Segment(
                    value="3",
                    label=ft.Text("3"),
                ),
                ft.Segment(
                    value="4",
                    icon=ft.Icons.LOOKS_4,
                ),
            ],
        ),
        key="sb",
    )
    flet_app.page.add(scr_1)
    await flet_app.tester.pump_and_settle()

    flet_app.assert_screenshot(
        "theme_1",
        await scr_1.capture(pixel_ratio=flet_app.screenshots_pixel_ratio),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_selection_round_trip(flet_app: ftt.FletTestApp):
    """A selection made in the client is a set in Python, and Python's own
    in-place change to it reaches the client."""
    changes = []
    button = ft.SegmentedButton(
        selected={"1"},
        allow_multiple_selection=True,
        segments=[ft.Segment(value=v, label=v) for v in ("1", "2", "3")],
        on_change=lambda e: changes.append(e.data),
    )
    flet_app.page.add(button)
    flet_app.page.update()
    await flet_app.tester.pump_and_settle()

    await flet_app.tester.tap(await flet_app.tester.find_by_text("2"))
    await flet_app.tester.pump_and_settle()
    assert button.selected == {"1", "2"}
    assert isinstance(button.selected, set)

    # In place: only "3" is sent, on top of the client's own {"1", "2"}.
    button.selected.add("3")
    button.update()
    await flet_app.tester.pump_and_settle()

    # The client reports what it holds when the next segment is tapped.
    await flet_app.tester.tap(await flet_app.tester.find_by_text("1"))
    await flet_app.tester.pump_and_settle()
    assert button.selected == {"2", "3"}
    assert sorted(changes[-1]) == ["2", "3"]


@pytest.mark.asyncio(loop_scope="function")
async def test_selection_in_client_order_round_trip(flet_app: ftt.FletTestApp):
    """A Python change applies to a selection the client holds in its own,
    unsorted order."""
    changes = []
    button = ft.SegmentedButton(
        selected={"2"},
        allow_multiple_selection=True,
        segments=[ft.Segment(value=v, label=v) for v in ("1", "2", "3")],
        on_change=lambda e: changes.append(e.data),
    )
    flet_app.page.add(button)
    flet_app.page.update()
    await flet_app.tester.pump_and_settle()

    await flet_app.tester.tap(await flet_app.tester.find_by_text("1"))
    await flet_app.tester.pump_and_settle()
    assert changes[-1] == ["2", "1"]  # the client keeps its own order

    button.selected.discard("1")
    button.update()
    await flet_app.tester.pump_and_settle()

    await flet_app.tester.tap(await flet_app.tester.find_by_text("3"))
    await flet_app.tester.pump_and_settle()
    assert button.selected == {"2", "3"}
    assert sorted(changes[-1]) == ["2", "3"]
