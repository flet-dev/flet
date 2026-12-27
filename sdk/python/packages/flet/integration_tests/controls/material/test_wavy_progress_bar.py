import pytest

import flet as ft
import flet.testing as ftt


@pytest.mark.asyncio(loop_scope="module")
async def test_determinate(flet_app: ftt.FletTestApp, request):
    """The active part is a wave, which is flat close to the start and the end."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                # A moving wave would make the screenshot depend on the time.
                ft.WavyProgressBar(value=value, width=300, wave_speed=0)
                for value in (0, 0.05, 0.3, 0.6, 1)
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_properties(flet_app: ftt.FletTestApp, request):
    """The colors and the dimensions of the wave can be changed."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.WavyProgressBar(
            value=0.6,
            width=300,
            color=ft.Colors.GREEN,
            bgcolor=ft.Colors.AMBER_200,
            stroke_width=8,
            track_gap=10,
            amplitude=6,
            wavelength=60,
            wave_speed=0,
        ),
    )
