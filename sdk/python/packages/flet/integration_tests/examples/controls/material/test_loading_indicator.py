from itertools import pairwise

import pytest

import examples.controls.material.loading_indicator.basic.main as basic
import flet as ft
import flet.testing as ftt


@pytest.mark.asyncio(loop_scope="function")
async def test_image_for_docs(flet_app_function: ftt.FletTestApp, request):
    """Renders the image of the docs page."""
    flet_app_function.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app_function.assert_control_screenshot(
        request.node.name,
        ft.LoadingIndicator(value=0.75, contained=True),
        bgcolor=ft.Colors.SURFACE,
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app_function: ftt.FletTestApp):
    """The indeterminate indicator keeps moving.

    Its frames depend on the time, so they aren't compared with golden images.
    """
    app = flet_app_function
    app.page.enable_screenshots = True
    app.resize_page(350, 150)
    app.page.update()
    await app.tester.pump_and_settle()

    # Added after the start, as a page that never stops moving doesn't settle.
    basic.main(app.page)
    app.page.update()
    await app.tester.pump(ft.Duration(milliseconds=500))
    frames = await app.page.take_animation(
        "basic", [50] * 60, pixel_ratio=app.screenshots_pixel_ratio
    )
    assert all(a != b for a, b in pairwise(frames))
    # With the time a capture takes, 90 ms is about the real time between frames.
    app.create_gif(frames=frames, output_name="basic", duration=90)
