import pytest

import flet as ft
import flet.testing as ftt


def _toolbar(**kwargs) -> ft.FloatingToolbar:
    """Returns a toolbar with three icon buttons and the properties in `kwargs`."""
    return ft.FloatingToolbar(
        controls=[
            ft.IconButton(ft.Icons.FORMAT_BOLD),
            ft.IconButton(ft.Icons.FORMAT_ITALIC),
            ft.IconButton(ft.Icons.FORMAT_UNDERLINED),
        ],
        **kwargs,
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_horizontal(flet_app: ftt.FletTestApp, request):
    """A toolbar uses the standard, the vibrant or its own colors."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                _toolbar(),
                _toolbar(vibrant=True),
                _toolbar(bgcolor=ft.Colors.AMBER_100, elevation=6),
                _toolbar(
                    floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD)
                ),
                _toolbar(
                    vibrant=True,
                    floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD),
                ),
            ],
            margin=10,
        ),
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_vertical(flet_app: ftt.FletTestApp, request):
    """A vertical toolbar lays out its actions and its main action in a column."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Container(
            _toolbar(
                direction=ft.Axis.VERTICAL,
                floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD),
            ),
            padding=10,
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_collapse(flet_app_function: ftt.FletTestApp):
    """A collapsed toolbar shows only its main action, and expands again."""
    app = flet_app_function
    toolbar = _toolbar(
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD)
    )
    app.page.theme_mode = ft.ThemeMode.LIGHT
    app.page.enable_screenshots = True
    app.resize_page(400, 300)
    app.page.floating_action_button = toolbar
    app.page.floating_action_button_location = (
        ft.FloatingActionButtonLocation.CENTER_FLOAT
    )
    app.page.update()
    await app.tester.pump_and_settle()

    for expanded, name in ((False, "collapsed"), (True, "expanded")):
        toolbar.expanded = expanded
        toolbar.update()
        await app.tester.pump_and_settle()
        app.assert_screenshot(
            name,
            await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
        )
