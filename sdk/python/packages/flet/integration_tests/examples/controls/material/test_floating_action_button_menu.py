import pytest

import examples.controls.material.floating_action_button_menu.basic.main as basic
import flet as ft
import flet.testing as ftt


async def _screenshot(app: ftt.FletTestApp, name: str):
    """Compares the page with the golden image `name`."""
    app.assert_screenshot(
        name,
        await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
    )


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": basic.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app_function: ftt.FletTestApp):
    """Opens the menu and chooses an action, which closes it."""
    app = flet_app_function
    app.page.enable_screenshots = True
    app.resize_page(300, 350)
    app.page.update()
    await app.tester.pump_and_settle()
    await _screenshot(app, "basic_1")

    await app.tester.tap(await app.tester.find_by_icon(ft.Icons.ADD))
    await app.tester.pump_and_settle()
    await _screenshot(app, "basic_2")

    await app.tester.tap(await app.tester.find_by_text("Photo"))
    await app.tester.pump_and_settle()
    assert (await app.tester.find_by_text("New photo")).count == 1
    await _screenshot(app, "basic_3")

    app.create_gif(
        [f"basic_{i}" for i in range(1, 4)], output_name="basic", duration=1500
    )
