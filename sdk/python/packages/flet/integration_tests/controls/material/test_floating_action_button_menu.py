import pytest

import flet as ft
import flet.testing as ftt


@pytest.mark.asyncio(loop_scope="function")
async def test_open_and_choose(flet_app_function: ftt.FletTestApp):
    """The button opens a menu over the page, and choosing an action closes it."""
    app = flet_app_function
    events = []
    menu = ft.FloatingActionButtonMenu(
        on_change=lambda e: events.append(e.data),
        items=[
            ft.FloatingActionButtonMenuItem("Document", icon=ft.Icons.DESCRIPTION),
            ft.FloatingActionButtonMenuItem(
                "Photo",
                icon=ft.Icons.PHOTO,
                on_click=lambda e: events.append("photo"),
            ),
            ft.FloatingActionButtonMenuItem(
                "Folder", icon=ft.Icons.FOLDER, disabled=True
            ),
        ],
    )
    app.page.theme_mode = ft.ThemeMode.LIGHT
    app.page.enable_screenshots = True
    app.resize_page(400, 400)
    app.page.floating_action_button = menu
    app.page.update()
    await app.tester.pump_and_settle()
    app.assert_screenshot(
        "closed",
        await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
    )

    await app.tester.tap(await app.tester.find_by_icon(ft.Icons.ADD))
    await app.tester.pump_and_settle()
    assert menu.open is True
    app.assert_screenshot(
        "open",
        await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
    )

    await app.tester.tap(await app.tester.find_by_text("Photo"))
    await app.tester.pump_and_settle()
    assert menu.open is False
    assert events == [True, False, "photo"]


@pytest.mark.asyncio(loop_scope="function")
async def test_opens_down_from_python(flet_app_function: ftt.FletTestApp):
    """Setting `open` in Python opens the menu, downward from the top of the page."""
    app = flet_app_function
    menu = ft.FloatingActionButtonMenu(
        icon=ft.Icons.EDIT,
        open_icon=ft.Icons.EXPAND_LESS,
        items=[
            ft.FloatingActionButtonMenuItem("Document"),
            ft.FloatingActionButtonMenuItem("Photo"),
        ],
    )
    app.page.theme_mode = ft.ThemeMode.LIGHT
    app.page.enable_screenshots = True
    app.resize_page(400, 400)
    app.page.add(menu)
    await app.tester.pump_and_settle()

    menu.open = True
    menu.update()
    await app.tester.pump_and_settle()
    app.assert_screenshot(
        "open_down",
        await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
    )
