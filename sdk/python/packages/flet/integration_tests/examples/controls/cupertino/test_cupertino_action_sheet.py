import pytest

import flet as ft
import flet.testing as ftt
from examples.controls.cupertino.cupertino_action_sheet.cupertino_action_sheet import (
    main as basic,
)


@pytest.mark.asyncio(loop_scope="function")
async def test_image_for_docs(flet_app_function: ftt.FletTestApp, request):
    page = flet_app_function.page
    page.theme_mode = ft.ThemeMode.LIGHT
    page.enable_screenshots = True
    flet_app_function.resize_page(400, 400)
    page.update()
    await flet_app_function.tester.pump_and_settle()

    sheet = ft.CupertinoActionSheet(
        title=ft.Text("Choose an option"),
        message=ft.Text("Select what you would like to do."),
        actions=[
            ft.CupertinoActionSheetAction(content=ft.Text("Save")),
            ft.CupertinoActionSheetAction(content=ft.Text("Delete"), destructive=True),
        ],
        cancel=ft.CupertinoActionSheetAction(content=ft.Text("Cancel")),
    )
    page.add(sheet)
    await flet_app_function.tester.pump_and_settle()
    flet_app_function.assert_screenshot(
        request.node.name,
        await flet_app_function.page.take_screenshot(
            pixel_ratio=flet_app_function.screenshots_pixel_ratio
        ),
    )


async def _screenshot(flet_app: ftt.FletTestApp, name: str):
    """Compares the page with the golden image `name`."""
    flet_app.assert_screenshot(
        name,
        await flet_app.page.take_screenshot(
            pixel_ratio=flet_app.screenshots_pixel_ratio
        ),
    )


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


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": basic.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app_function: ftt.FletTestApp):
    """Opens the action sheet, then an action logs its name and closes it."""
    app = flet_app_function
    app.page.theme_mode = ft.ThemeMode.LIGHT
    app.page.enable_screenshots = True
    app.resize_page(400, 600)
    app.page.update()
    await app.tester.pump_and_settle()

    await app.tester.tap(await app.tester.find_by_text("Open CupertinoBottomSheet"))
    assert await _wait_for_text(app, "Default Action", 1) == 1
    await _screenshot(app, "basic")

    await app.tester.tap(await app.tester.find_by_text("Default Action"))
    assert await _wait_for_text(app, "Default Action", 0) == 0
    assert await _wait_for_text(app, "Action clicked: Default Action", 1) == 1
