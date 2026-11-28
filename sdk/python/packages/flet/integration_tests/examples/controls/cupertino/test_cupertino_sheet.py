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


async def _tap_text(flet_app: ftt.FletTestApp, text: str):
    """Taps the control that shows `text` and waits until the page settles."""
    await flet_app.tester.tap(await flet_app.tester.find_by_text(text))
    await flet_app.tester.pump_and_settle()


async def _wait_for_text(flet_app: ftt.FletTestApp, text: str) -> int:
    """Settles the page until `text` shows, for changes made by Python in an event
    handler, and returns how many controls show it."""
    for _ in range(10):
        await flet_app.tester.pump_and_settle()
        count = (await flet_app.tester.find_by_text(text)).count
        if count:
            return count
    return 0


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
    await _screenshot(flet_app_function, "basic_2")

    await _tap_text(flet_app_function, "Close")
    assert await _wait_for_text(flet_app_function, "Sheet dismissed") == 1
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
    await _screenshot(flet_app_function, "stacked_sheets_1")

    await _tap_text(flet_app_function, "Open another sheet")
    assert (await flet_app_function.tester.find_by_text("Sheet 2")).count == 1
    await _screenshot(flet_app_function, "stacked_sheets_2")

    # Each sheet has a Close button; the last one is on the top sheet.
    await flet_app_function.tester.tap(
        (await flet_app_function.tester.find_by_text("Close")).last
    )
    await flet_app_function.tester.pump_and_settle()
    assert (await flet_app_function.tester.find_by_text("Sheet 2")).count == 0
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
    await _screenshot(flet_app_function, "picker_1")

    await _tap_text(flet_app_function, "Douala")
    assert (
        await flet_app_function.tester.find_by_text("Selected city: Douala")
    ).count == 1
    await _screenshot(flet_app_function, "picker_2")

    flet_app_function.create_gif(
        [f"picker_{i}" for i in range(1, 3)], output_name="picker", duration=2000
    )
