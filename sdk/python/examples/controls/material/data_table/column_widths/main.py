import flet as ft


def main(page: ft.Page):
    def cell_text(value: str) -> ft.Text:
        """A helper to truncate any overflowing cell text with an ellipsis."""
        return ft.Text(value, overflow=ft.TextOverflow.ELLIPSIS, max_lines=1)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.DataTable(
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                min_content_width=600,
                columns=[
                    # Fixed width: best for predictable, short fields.
                    ft.DataColumn(label="Name", width=140),
                    # Relative size S: a small share of the remaining width.
                    ft.DataColumn(label="Role", size=ft.DataColumnSize.S),
                    # Relative size L: the largest share of what is left.
                    ft.DataColumn(label="Recent work", size=ft.DataColumnSize.L),
                ],
                rows=[
                    ft.DataRow(
                        cells=[
                            ft.DataCell(cell_text("Alice Nakamura")),
                            ft.DataCell(cell_text("Engineer")),
                            ft.DataCell(
                                cell_text(
                                    "Led the migration of our checkout service "
                                    "to a set of composable workers, cutting "
                                    "p99 latency in half."
                                )
                            ),
                        ]
                    ),
                    ft.DataRow(
                        cells=[
                            # Longer than 140px: shows an ellipsis in a fixed column.
                            ft.DataCell(cell_text("Bartholomew Laurent-Fitzgerald")),
                            ft.DataCell(cell_text("Designer")),
                            ft.DataCell(
                                cell_text(
                                    "Rebuilt the onboarding flow and maintains "
                                    "the internal design-system token registry."
                                )
                            ),
                        ]
                    ),
                    ft.DataRow(
                        cells=[
                            ft.DataCell(cell_text("Chen")),
                            ft.DataCell(cell_text("PM")),
                            ft.DataCell(
                                cell_text("Owns the Platform Reliability roadmap.")
                            ),
                        ]
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
