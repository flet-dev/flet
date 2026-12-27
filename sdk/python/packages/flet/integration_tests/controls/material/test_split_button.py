import pytest

import flet as ft
import flet.testing as ftt


@pytest.mark.asyncio(loop_scope="module")
async def test_variants(flet_app: ftt.FletTestApp, request):
    """Each variant has its own colors, also when it's disabled."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                ft.SplitButton(
                    "Send",
                    icon=ft.Icons.SEND,
                    variant=variant,
                    disabled=disabled,
                    items=[ft.PopupMenuItem("Save draft")],
                )
                for variant in ft.ButtonVariant
                for disabled in (False, True)
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="module")
async def test_sizes(flet_app: ftt.FletTestApp, request):
    """The size sets the height, the label and the corners of both parts."""
    flet_app.page.theme_mode = ft.ThemeMode.LIGHT
    await flet_app.assert_control_screenshot(
        request.node.name,
        ft.Column(
            [
                ft.SplitButton(
                    "Send", size=size, items=[ft.PopupMenuItem("Save draft")]
                )
                for size in ft.ButtonSizeVariant
            ]
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_menu(flet_app_function: ftt.FletTestApp):
    """The main part is clicked on its own, and the other part opens the menu."""
    app = flet_app_function
    events = []
    app.page.theme_mode = ft.ThemeMode.LIGHT
    app.page.enable_screenshots = True
    app.resize_page(400, 300)
    app.page.add(
        ft.SplitButton(
            "Send",
            icon=ft.Icons.SEND,
            on_click=lambda e: events.append("click"),
            on_open=lambda e: events.append("open"),
            on_close=lambda e: events.append("close"),
            items=[
                ft.PopupMenuItem("Schedule send", icon=ft.Icons.SCHEDULE),
                ft.PopupMenuItem(
                    "Save draft",
                    icon=ft.Icons.DRAFTS,
                    on_click=lambda e: events.append("item"),
                ),
            ],
        )
    )
    await app.tester.pump_and_settle()

    await app.tester.tap(await app.tester.find_by_text("Send"))
    await app.tester.pump_and_settle()
    assert events == ["click"]

    await app.tester.tap(await app.tester.find_by_icon(ft.Icons.KEYBOARD_ARROW_DOWN))
    await app.tester.pump_and_settle()
    assert events == ["click", "open"]
    app.assert_screenshot(
        "menu_open",
        await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
    )

    await app.tester.tap(await app.tester.find_by_text("Save draft"))
    await app.tester.pump_and_settle()
    assert sorted(events) == ["click", "close", "item", "open"]
    assert (await app.tester.find_by_text("Save draft")).count == 0
