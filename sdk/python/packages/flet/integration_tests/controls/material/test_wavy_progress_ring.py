import pytest

import flet as ft
import flet.testing as ftt


@pytest.mark.asyncio(loop_scope="module")
async def test_determinate(flet_app: ftt.FletTestApp, request):
    """The active part is a wave, which is flat close to the start and the end."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Row(
            [
                # A moving wave would make the screenshot depend on the time.
                ft.WavyProgressRing(value=value, wave_speed=0)
                for value in (0, 0.05, 0.3, 0.6, 1)
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_properties(flet_app: ftt.FletTestApp, request):
    """The colors and the dimensions of the ring and its wave can be changed."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.WavyProgressRing(
            value=0.6,
            width=96,
            height=96,
            color=ft.Colors.GREEN,
            bgcolor=ft.Colors.AMBER_200,
            stroke_width=8,
            track_gap=8,
            amplitude=3,
            wavelength=30,
            wave_speed=0,
        ),
    )
