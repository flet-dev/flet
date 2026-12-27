import pytest

import flet as ft
import flet.testing as ftt
from examples.controls.material.floating_toolbar.collapse_on_scroll import (
    main as collapse_on_scroll,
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
        ft.Container(
            ft.FloatingToolbar(
                vibrant=True,
                controls=[
                    ft.IconButton(ft.Icons.ARCHIVE_OUTLINED),
                    ft.IconButton(ft.Icons.DELETE_OUTLINED),
                    ft.IconButton(ft.Icons.MARK_EMAIL_UNREAD_OUTLINED),
                ],
                floating_action_button=ft.FloatingActionButton(icon=ft.Icons.EDIT),
            ),
            # Room for the shadow.
            padding=10,
        ),
        bgcolor=ft.Colors.SURFACE,
    )


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": collapse_on_scroll.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_collapse_on_scroll(flet_app_function: ftt.FletTestApp):
    """Scrolling down collapses the toolbar, and scrolling up expands it."""
    app = flet_app_function
    app.page.enable_screenshots = True
    app.resize_page(400, 400)
    app.page.update()
    await app.tester.pump_and_settle()
    toolbar = app.page.floating_action_button
    await _screenshot(app, "collapse_on_scroll_1")

    for number, scroll_by in ((2, 200), (3, -100)):
        await app.tester.drag_from(ft.Offset(200, 200), ft.Offset(0, -scroll_by))
        # Python changes the toolbar when it gets the scroll event.
        for _ in range(20):
            await app.tester.pump_and_settle()
            if toolbar.expanded == (scroll_by < 0):
                break
        assert toolbar.expanded == (scroll_by < 0)
        await app.tester.pump_and_settle()
        await _screenshot(app, f"collapse_on_scroll_{number}")

    app.create_gif(
        [f"collapse_on_scroll_{i}" for i in range(1, 4)],
        output_name="collapse_on_scroll",
        duration=1500,
    )
