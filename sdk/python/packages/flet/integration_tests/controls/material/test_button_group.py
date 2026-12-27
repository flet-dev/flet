import pytest

import flet as ft
import flet.testing as ftt


def _items(*labels: str) -> list[ft.ButtonGroupItem]:
    """Returns a group item for each of `labels`, with the label as its value."""
    return [ft.ButtonGroupItem(label, value=label) for label in labels]


@pytest.mark.asyncio(loop_scope="module")
async def test_standard(flet_app: ftt.FletTestApp, request):
    """A standard group shows separate buttons, and an item can have its own variant."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.ButtonGroup(
            size=ft.ButtonSizeVariant.MEDIUM,
            variant=ft.ButtonVariant.TONAL,
            items=[
                ft.ButtonGroupItem(icon=ft.Icons.SKIP_PREVIOUS),
                ft.ButtonGroupItem(
                    "Play",
                    icon=ft.Icons.PLAY_ARROW,
                    variant=ft.ButtonVariant.FILLED,
                ),
                ft.ButtonGroupItem(icon=ft.Icons.SKIP_NEXT),
            ],
        ),
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_connected_variants(flet_app: ftt.FletTestApp, request):
    """Each variant has its own colors for selected, unselected and disabled buttons."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                ft.ButtonGroup(
                    connected=True,
                    selectable=True,
                    selected={"Day"},
                    variant=variant,
                    disabled=disabled,
                    items=_items("Day", "Week", "Month"),
                )
                for variant in ft.ButtonVariant
                for disabled in (False, True)
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_connected_sizes(flet_app: ftt.FletTestApp, request):
    """The size sets the height, the labels and the corners of a connected group."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                ft.ButtonGroup(
                    connected=True,
                    selectable=True,
                    selected={"B"},
                    size=size,
                    shape=shape,
                    items=_items("A", "B", "C"),
                )
                for size, shape in (
                    (ft.ButtonSizeVariant.X_SMALL, ft.ButtonShapeVariant.ROUND),
                    (ft.ButtonSizeVariant.SMALL, ft.ButtonShapeVariant.SQUARE),
                    (ft.ButtonSizeVariant.MEDIUM, ft.ButtonShapeVariant.ROUND),
                    (ft.ButtonSizeVariant.LARGE, ft.ButtonShapeVariant.SQUARE),
                )
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_selection(flet_app_function: ftt.FletTestApp):
    """Tapping buttons selects and unselects them, and shows it."""
    app = flet_app_function
    changes = []
    group = ft.ButtonGroup(
        connected=True,
        selectable=True,
        allow_multiple_selection=True,
        selected={"Bold"},
        items=[
            ft.ButtonGroupItem(
                "Bold",
                value="Bold",
                icon=ft.Icons.FORMAT_BOLD,
                selected_icon=ft.Icons.CHECK,
            ),
            ft.ButtonGroupItem(
                "Italic",
                value="Italic",
                icon=ft.Icons.FORMAT_ITALIC,
                selected_icon=ft.Icons.CHECK,
            ),
        ],
        on_change=lambda e: changes.append(e.data),
    )
    app.page.theme_mode = ft.ThemeMode.LIGHT
    app.page.add(screenshot := ft.Screenshot(group))
    await app.tester.pump_and_settle()

    await app.tester.tap(await app.tester.find_by_text("Italic"))
    await app.tester.pump_and_settle()
    assert group.selected == {"Bold", "Italic"}

    await app.tester.tap(await app.tester.find_by_text("Bold"))
    await app.tester.pump_and_settle()
    assert group.selected == {"Italic"}

    # The last selected button stays selected.
    await app.tester.tap(await app.tester.find_by_text("Italic"))
    await app.tester.pump_and_settle()
    assert group.selected == {"Italic"}
    assert [sorted(change) for change in changes] == [["Bold", "Italic"], ["Italic"]]

    app.assert_screenshot(
        "selection",
        await screenshot.capture(pixel_ratio=app.screenshots_pixel_ratio),
    )
