import datetime

import pytest
import pytest_asyncio

import flet as ft
import flet.testing as ftt


# Create a new flet_app instance for each test method
@pytest_asyncio.fixture(scope="function", autouse=True)
def flet_app(flet_app_function):
    return flet_app_function


@pytest.mark.asyncio(loop_scope="function")
async def test_basic(flet_app: ftt.FletTestApp, request):
    flet_app.page.enable_screenshots = True
    flet_app.resize_page(400, 600)
    flet_app.page.update()

    flet_app.page.show_dialog(
        ft.CupertinoBottomSheet(
            height=220,
            content=ft.CupertinoDatePicker(
                value=datetime.datetime(year=2024, month=8, day=15),
                date_picker_mode=ft.CupertinoDatePickerMode.DATE_AND_TIME,
            ),
        )
    )

    await flet_app.tester.pump_and_settle()
    flet_app.assert_screenshot(
        request.node.name,
        await flet_app.page.take_screenshot(
            pixel_ratio=flet_app.screenshots_pixel_ratio
        ),
    )


@pytest.mark.asyncio(loop_scope="function")
async def test_locale(flet_app: ftt.FletTestApp, request):
    flet_app.page.enable_screenshots = True
    flet_app.resize_page(400, 600)
    flet_app.page.update()

    flet_app.page.show_dialog(
        ft.CupertinoBottomSheet(
            height=220,
            content=ft.CupertinoDatePicker(
                locale=ft.Locale("zh", "Hans"),
                value=datetime.datetime(year=2024, month=8, day=15),
                date_picker_mode=ft.CupertinoDatePickerMode.DATE_AND_TIME,
            ),
        )
    )

    await flet_app.tester.pump_and_settle()
    flet_app.assert_screenshot(
        request.node.name,
        await flet_app.page.take_screenshot(
            pixel_ratio=flet_app.screenshots_pixel_ratio
        ),
    )
