import pytest

import flet as ft
import flet.testing as ftt


@pytest.mark.asyncio(loop_scope="module")
async def test_determinate(flet_app: ftt.FletTestApp, request):
    """The indicator morphs from a circle to a burst as its value grows."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                ft.Row(
                    [
                        ft.LoadingIndicator(value=value, **properties)
                        for value in (0, 0.25, 0.5, 0.75, 1)
                    ]
                )
                for properties in (
                    {},
                    {"contained": True},
                    {
                        "contained": True,
                        "color": ft.Colors.WHITE,
                        "bgcolor": ft.Colors.GREEN,
                        "width": 72,
                        "height": 72,
                    },
                )
            ]
        ),
    )
