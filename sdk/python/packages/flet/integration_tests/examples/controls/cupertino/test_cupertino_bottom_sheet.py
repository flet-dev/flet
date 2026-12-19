import datetime

import pytest

import flet as ft
import flet.testing as ftt
from examples.controls.cupertino.cupertino_bottom_sheet.picker_toolbar import (
    main as picker_toolbar,
)


class _FixedDatetime(datetime.datetime):
    """A `datetime` whose `now()` is a fixed day, so the screenshots don't change."""

    @classmethod
    def now(cls, tz=None):
        """Returns January 15, 2026."""
        return cls(2026, 1, 15, tzinfo=tz)


picker_toolbar.datetime = _FixedDatetime


async def _screenshot(flet_app: ftt.FletTestApp, name: str):
    """Compares the page with the golden image `name`."""
    flet_app.assert_screenshot(
        name,
        await flet_app.page.take_screenshot(
            pixel_ratio=flet_app.screenshots_pixel_ratio
        ),
    )


async def _wait_for_text(flet_app: ftt.FletTestApp, text: str, count: int) -> int:
    """Settles the page until `count` controls show `text`, so that changes Python
    makes in an event handler have arrived, and returns how many show it."""
    found = -1
    for _ in range(20):
        await flet_app.tester.pump_and_settle()
        found = (await flet_app.tester.find_by_text(text)).count
        if found == count:
            break
    return found


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": picker_toolbar.main}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_picker_toolbar(flet_app_function: ftt.FletTestApp):
    """Opens the picker sheet, then Done shows the date and closes it."""
    app = flet_app_function
    app.page.theme_mode = ft.ThemeMode.LIGHT
    app.page.enable_screenshots = True
    app.resize_page(400, 600)
    app.page.update()
    await app.tester.pump_and_settle()

    await app.tester.tap(await app.tester.find_by_text("Choose a date"))
    assert await _wait_for_text(app, "Done", 1) == 1
    await _screenshot(app, "picker_toolbar")

    await app.tester.tap(await app.tester.find_by_text("Done"))
    assert await _wait_for_text(app, "Done", 0) == 0
    assert await _wait_for_text(app, "Selected date: January 15, 2026", 1) == 1
