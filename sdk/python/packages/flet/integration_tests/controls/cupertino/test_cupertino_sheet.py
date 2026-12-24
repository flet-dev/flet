import pytest

import flet as ft
import flet.testing as ftt


async def _show_sheet(
    flet_app: ftt.FletTestApp, sheet: ft.CupertinoSheet
) -> ft.CupertinoSheet:
    """Shows `sheet` over a page with some content and waits until it settles."""
    page = flet_app.page
    page.theme_mode = ft.ThemeMode.LIGHT
    page.enable_screenshots = True
    flet_app.resize_page(400, 600)
    page.add(ft.Text("Page content", size=24))
    page.show_dialog(sheet)
    page.update()
    await flet_app.tester.pump_and_settle()
    return sheet


@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app_function: ftt.FletTestApp, request):
    """The sheet slides over the page, which shrinks back behind it."""
    await _show_sheet(
        flet_app_function,
        ft.CupertinoSheet(
            content=ft.Container(
                padding=ft.Padding.all(20),
                content=ft.Text("Sheet content"),
            ),
        ),
    )

    assert (await flet_app_function.tester.find_by_text("Sheet content")).count == 1
    flet_app_function.assert_screenshot(
        request.node.name,
        await flet_app_function.page.take_screenshot(
            pixel_ratio=flet_app_function.screenshots_pixel_ratio
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_properties(flet_app_function: ftt.FletTestApp, request):
    """Applies `bgcolor`, `show_drag_handle` and `top_gap`."""
    await _show_sheet(
        flet_app_function,
        ft.CupertinoSheet(
            bgcolor=ft.CupertinoColors.SYSTEM_TEAL,
            show_drag_handle=True,
            top_gap=0.4,
            content=ft.SafeArea(
                content=ft.Container(
                    padding=ft.Padding.all(20),
                    content=ft.Text("Sheet content"),
                ),
            ),
        ),
    )

    flet_app_function.assert_screenshot(
        request.node.name,
        await flet_app_function.page.take_screenshot(
            pixel_ratio=flet_app_function.screenshots_pixel_ratio
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_drag_down_dismisses(flet_app_function: ftt.FletTestApp):
    """Dragging the sheet down closes it and calls `on_dismiss`."""
    dismissed = []
    sheet = await _show_sheet(
        flet_app_function,
        ft.CupertinoSheet(
            on_dismiss=lambda e: dismissed.append(e.control),
            content=ft.Container(
                padding=ft.Padding.all(20),
                content=ft.Text("Sheet content"),
            ),
        ),
    )

    await flet_app_function.tester.drag(
        await flet_app_function.tester.find_by_text("Sheet content"),
        ft.Offset(0, 500),
    )
    await flet_app_function.tester.pump_and_settle()

    assert (await flet_app_function.tester.find_by_text("Sheet content")).count == 0
    assert dismissed == [sheet]
    assert not sheet.open


@pytest.mark.asyncio(loop_scope="function")
async def test_drag_disabled(flet_app_function: ftt.FletTestApp):
    """With `enable_drag=False`, dragging the sheet down leaves it open."""
    dismissed = []
    sheet = await _show_sheet(
        flet_app_function,
        ft.CupertinoSheet(
            enable_drag=False,
            on_dismiss=lambda e: dismissed.append(e.control),
            content=ft.Container(
                padding=ft.Padding.all(20),
                content=ft.Text("Sheet content"),
            ),
        ),
    )

    await flet_app_function.tester.drag(
        await flet_app_function.tester.find_by_text("Sheet content"),
        ft.Offset(0, 500),
    )
    await flet_app_function.tester.pump_and_settle()

    assert (await flet_app_function.tester.find_by_text("Sheet content")).count == 1
    assert dismissed == []
    assert sheet.open


@pytest.mark.asyncio(loop_scope="function")
async def test_pop_dialog_dismisses(flet_app_function: ftt.FletTestApp):
    """`page.pop_dialog()` closes the sheet and calls `on_dismiss`."""
    dismissed = []
    sheet = await _show_sheet(
        flet_app_function,
        ft.CupertinoSheet(
            on_dismiss=lambda e: dismissed.append(e.control),
            content=ft.Text("Sheet content"),
        ),
    )

    flet_app_function.page.pop_dialog()
    await flet_app_function.tester.pump_and_settle()

    assert (await flet_app_function.tester.find_by_text("Sheet content")).count == 0
    assert dismissed == [sheet]
