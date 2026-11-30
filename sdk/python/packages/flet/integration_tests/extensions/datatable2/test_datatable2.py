"""
flet-datatable2's deprecated DataTable2 renders as before.

These are the old flet-datatable2 examples, built with the deprecated shims,
against the goldens taken before DataTable2 moved into ft.DataTable.
"""

import pytest

import flet as ft
import flet.testing as ftt

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

fdt = pytest.importorskip("flet_datatable2")


def _cell_text(value: str) -> ft.Text:
    return ft.Text(value, overflow=ft.TextOverflow.ELLIPSIS, max_lines=1)


def empty_state(page: ft.Page):
    page.add(
        ft.SafeArea(
            expand=True,
            content=fdt.DataTable2(
                expand=True,
                empty=ft.Text("This table is empty."),
                columns=[
                    fdt.DataColumn2(label=ft.Text("First name")),
                    fdt.DataColumn2(label=ft.Text("Last name")),
                    fdt.DataColumn2(label=ft.Text("Age"), numeric=True),
                ],
            ),
        )
    )


def column_widths(page: ft.Page):
    page.add(
        ft.SafeArea(
            expand=True,
            content=fdt.DataTable2(
                expand=True,
                min_width=600,
                columns=[
                    fdt.DataColumn2(label="Name", fixed_width=140),
                    fdt.DataColumn2(label="Role", size=fdt.DataColumnSize.S),
                    fdt.DataColumn2(label="Recent work", size=fdt.DataColumnSize.L),
                ],
                rows=[
                    ft.DataRow(
                        cells=[
                            ft.DataCell(_cell_text("Alice Nakamura")),
                            ft.DataCell(_cell_text("Engineer")),
                            ft.DataCell(
                                _cell_text(
                                    "Led the migration of our checkout service "
                                    "to a set of composable workers, cutting "
                                    "p99 latency in half."
                                )
                            ),
                        ]
                    ),
                    ft.DataRow(
                        cells=[
                            ft.DataCell(_cell_text("Bartholomew Laurent-Fitzgerald")),
                            ft.DataCell(_cell_text("Designer")),
                            ft.DataCell(
                                _cell_text(
                                    "Rebuilt the onboarding flow and maintains "
                                    "the internal design-system token registry."
                                )
                            ),
                        ]
                    ),
                    ft.DataRow(
                        cells=[
                            ft.DataCell(_cell_text("Chen")),
                            ft.DataCell(_cell_text("PM")),
                            ft.DataCell(
                                _cell_text("Owns the Platform Reliability roadmap.")
                            ),
                        ]
                    ),
                ],
            ),
        )
    )


async def _screenshot(app: ftt.FletTestApp, name: str, width: int, height: int):
    app.page.enable_screenshots = True
    app.resize_page(width, height)
    app.page.update()
    await app.tester.pump_and_settle()
    app.assert_screenshot(
        name,
        await app.page.take_screenshot(pixel_ratio=app.screenshots_pixel_ratio),
    )


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": empty_state}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_empty_state(flet_app_function: ftt.FletTestApp):
    await _screenshot(flet_app_function, "empty_state", 500, 200)


@pytest.mark.parametrize(
    "flet_app_function",
    [{"flet_app_main": column_widths}],
    indirect=True,
)
@pytest.mark.asyncio(loop_scope="function")
async def test_column_widths(flet_app_function: ftt.FletTestApp):
    await _screenshot(flet_app_function, "column_widths", 640, 260)
