import pytest

import examples.controls.cupertino.cupertino_sheet.cupertino_sheet.main as basic
import examples.controls.cupertino.cupertino_sheet.picker.main as picker
import examples.controls.cupertino.cupertino_sheet.stacked_sheets.main as stacked
import flet as ft
import flet.testing as ftt


async def _screenshot(flet_app: ftt.FletTestApp, name: str):
    """Compares the page with the golden image `name`."""
    flet_app.assert_screenshot(
        name,
        await flet_app.page.take_screenshot(
            pixel_ratio=flet_app.screenshots_pixel_ratio
        ),
    )


async def _tap_text(flet_app: ftt.FletTestApp, text: str, *, last: bool = False):
    """Taps the control that shows `text`, or the last one with `last`."""
    finder = await flet_app.tester.find_by_text(text)
    await flet_app.tester.tap(finder.last if last else finder)


async def _wait_for_text(flet_app: ftt.FletTestApp, text: str, count: int) -> int:
    """Settles the page until `count` controls show `text`, so that changes Python
    makes in an event handler have arrived, and returns how many show it."""
    found = -1
    for _ in range(20):
        await flet_app.tester.pump_and_settle()
        found = (await flet_app.tester.find_by_text(text)).count
        if found == count:
            break
    return found


async def _setup(flet_app: ftt.FletTestApp):
    """Prepares the page for screenshots."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    flet_app.page.enable_screenshots = True
    flet_app.resize_page(400, 600)
    flet_app.page.update()
    await flet_app.tester.pump_and_settle()


@pytest.mark.asyncio(loop_scope="function")
async def test_image_for_docs(flet_app_function: ftt.FletTestApp, request):
    """Renders the image of the docs page."""
    await _setup(flet_app_function)
    flet_app_function.page.add(ft.Text("Page content", size=24))
    flet_app_function.page.show_dialog(
        ft.CupertinoSheet(
            show_drag_handle=True,
            content=ft.SafeArea(
                content=ft.Container(
                    padding=ft.Padding.all(20),
                    content=ft.Text("Sheet content", size=20),
                ),
            ),
        )
    )
    await flet_app_function.tester.pump_and_settle()
    await _screenshot(flet_app_function, request.node.name)


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": basic.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app_function: ftt.FletTestApp):
    """Opens the sheet and closes it with its button, which logs a dismissal."""
    await _setup(flet_app_function)
    await _screenshot(flet_app_function, "basic_1")

    await _tap_text(flet_app_function, "Open CupertinoSheet")
    assert await _wait_for_text(flet_app_function, "Cupertino sheet", 1) == 1
    await _screenshot(flet_app_function, "basic_2")

    await _tap_text(flet_app_function, "Close")
    assert await _wait_for_text(flet_app_function, "Sheet dismissed", 1) == 1
    await _screenshot(flet_app_function, "basic_3")

    flet_app_function.create_gif(
        [f"basic_{i}" for i in range(1, 4)], output_name="basic", duration=2000
    )


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": stacked.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_stacked_sheets(flet_app_function: ftt.FletTestApp):
    """Stacks a second sheet over the first one, then closes it."""
    await _setup(flet_app_function)

    await _tap_text(flet_app_function, "Open sheet")
    assert await _wait_for_text(flet_app_function, "Sheet 1", 1) == 1
    await _screenshot(flet_app_function, "stacked_sheets_1")

    await _tap_text(flet_app_function, "Open another sheet")
    assert await _wait_for_text(flet_app_function, "Sheet 2", 1) == 1
    await _screenshot(flet_app_function, "stacked_sheets_2")

    # Each sheet has a Close button; the last one is on the top sheet.
    await _tap_text(flet_app_function, "Close", last=True)
    assert await _wait_for_text(flet_app_function, "Sheet 2", 0) == 0
    assert (await flet_app_function.tester.find_by_text("Sheet 1")).count == 1
    await _screenshot(flet_app_function, "stacked_sheets_3")

    flet_app_function.create_gif(
        [f"stacked_sheets_{i}" for i in range(1, 4)],
        output_name="stacked_sheets",
        duration=2000,
    )


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": picker.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_picker(flet_app_function: ftt.FletTestApp):
    """Picks a city in the sheet, which closes it and shows the choice."""
    await _setup(flet_app_function)

    await _tap_text(flet_app_function, "Choose a city")
    assert await _wait_for_text(flet_app_function, "Cancel", 1) == 1
    await _screenshot(flet_app_function, "picker_1")

    await _tap_text(flet_app_function, "Douala")
    assert await _wait_for_text(flet_app_function, "Cancel", 0) == 0
    assert await _wait_for_text(flet_app_function, "Selected city: Douala", 1) == 1
    await _screenshot(flet_app_function, "picker_2")

    flet_app_function.create_gif(
        [f"picker_{i}" for i in range(1, 3)], output_name="picker", duration=2000
    )
