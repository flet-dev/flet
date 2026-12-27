import pytest
import pytest_asyncio

import flet as ft
import flet.testing as ftt


# Create a new flet_app instance for each test method
@pytest_asyncio.fixture(scope="function", autouse=True)
def flet_app(flet_app_function):
    """Provides a fresh app in the expressive style to every test."""
    flet_app_function.page.theme_mode = ft.ThemeMode.LIGHT
    flet_app_function.page.theme = ft.Theme(
        style_variant=ft.StyleVariant.MATERIAL3_EXPRESSIVE
    )
    return flet_app_function


@pytest.mark.asyncio(loop_scope="function")
async def test_expressive_buttons(flet_app: ftt.FletTestApp, request):
    """Expressive buttons come in five sizes, two shapes and with toggle states."""
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                *(
                    ft.Row(
                        [
                            ft.FilledButton(
                                size.name,
                                style=ft.ButtonStyle(
                                    size_variant=size, shape_variant=shape
                                ),
                            )
                            for shape in ft.ButtonShapeVariant
                        ]
                    )
                    for size in ft.ButtonSizeVariant
                ),
                ft.Row(
                    [
                        button("Toggle", selected=selected)
                        for button in (ft.Button, ft.OutlinedButton)
                        for selected in (False, True)
                    ]
                ),
                ft.FloatingActionButton(icon=ft.Icons.ADD),
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_expressive_icon_buttons(flet_app: ftt.FletTestApp, request):
    """Expressive icon buttons come in three widths, for each of the five sizes."""
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                ft.Row(
                    [
                        ft.FilledIconButton(
                            ft.Icons.FAVORITE,
                            style=ft.ButtonStyle(
                                size_variant=size, icon_button_width=width
                            ),
                        )
                        for width in ft.IconButtonWidthVariant
                    ]
                )
                for size in ft.ButtonSizeVariant
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_material_shapes(flet_app: ftt.FletTestApp, request):
    """A button can take each of the predefined Material shapes."""
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Row(
            [
                ft.FilledIconButton(
                    ft.Icons.STAR,
                    width=64,
                    height=64,
                    style=ft.ButtonStyle(shape=ft.MaterialShapeBorder(shape=shape)),
                )
                for shape in ft.MaterialShape
            ],
            width=520,
            wrap=True,
        ),
    )
