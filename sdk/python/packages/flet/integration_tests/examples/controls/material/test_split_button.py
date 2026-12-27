import pytest

import examples.controls.material.split_button.basic.main as basic
import flet as ft
import flet.testing as ftt


async def _screenshot(app: ftt.FletTestApp, name: str):
    """Compares the page with the golden image `name`."""
    app.assert_screenshot(
        name,
        await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_image_for_docs(flet_app_function: ftt.FletTestApp, request):
    """Renders the image of the docs page."""
    flet_app_function.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app_function.assert_control_screenshot(
        request.node.name,
        ft.SplitButton(
            "Send",
            icon=ft.Icons.SEND,
            items=[ft.PopupMenuItem("Save draft")],
        ),
        bgcolor=ft.Colors.SURFACE,
    )


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": basic.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app_function: ftt.FletTestApp):
    """Clicks the main part, then opens the menu and chooses an item."""
    app = flet_app_function
    app.page.enable_screenshots = True
    app.resize_page(300, 200)
    app.page.update()
    await app.tester.pump_and_settle()
    await _screenshot(app, "basic_1")

    await app.tester.tap(await app.tester.find_by_text("Send"))
    await app.tester.pump_and_settle()
    assert (await app.tester.find_by_text("Sent")).count == 1
    await _screenshot(app, "basic_2")

    await app.tester.tap(await app.tester.find_by_icon(ft.Icons.KEYBOARD_ARROW_DOWN))
    await app.tester.pump_and_settle()
    await _screenshot(app, "basic_3")

    await app.tester.tap(await app.tester.find_by_text("Schedule send"))
    await app.tester.pump_and_settle()
    # Only the message shows the text: the menu is closed.
    assert (await app.tester.find_by_text("Schedule send")).count == 1
    await _screenshot(app, "basic_4")

    app.create_gif(
        [f"basic_{i}" for i in range(1, 5)], output_name="basic", duration=1500
    )
