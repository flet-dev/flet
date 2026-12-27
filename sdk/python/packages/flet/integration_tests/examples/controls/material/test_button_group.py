import pytest

import flet as ft
import flet.testing as ftt
from examples.controls.material.button_group.standard_and_connected import (
    main as standard_and_connected,
)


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
        ft.ButtonGroup(
            connected=True,
            selectable=True,
            selected={"week"},
            items=[
                ft.ButtonGroupItem("Day", value="day"),
                ft.ButtonGroupItem("Week", value="week"),
                ft.ButtonGroupItem("Month", value="month"),
            ],
        ),
        bgcolor=ft.Colors.SURFACE,
    )


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": standard_and_connected.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_standard_and_connected(flet_app_function: ftt.FletTestApp):
    """Clicks a button of the standard group and selects in both connected groups."""
    app = flet_app_function
    app.page.enable_screenshots = True
    app.resize_page(400, 300)
    app.page.update()
    await app.tester.pump_and_settle()
    await _screenshot(app, "standard_and_connected_1")

    await app.tester.tap(await app.tester.find_by_text("Play"))
    await app.tester.pump_and_settle()
    assert (await app.tester.find_by_text("Playing")).count == 1
    await _screenshot(app, "standard_and_connected_2")

    await app.tester.tap(await app.tester.find_by_text("Week"))
    await app.tester.pump_and_settle()
    assert (await app.tester.find_by_text("View: week")).count == 1
    await _screenshot(app, "standard_and_connected_3")

    for icon in (ft.Icons.FORMAT_BOLD, ft.Icons.FORMAT_ITALIC):
        await app.tester.tap(await app.tester.find_by_icon(icon))
        await app.tester.pump_and_settle()
    assert (await app.tester.find_by_text("Format: bold, italic")).count == 1
    await _screenshot(app, "standard_and_connected_4")

    app.create_gif(
        [f"standard_and_connected_{i}" for i in range(1, 5)],
        output_name="standard_and_connected",
        duration=1500,
    )
