from dataclasses import dataclass

import flet as ft


@dataclass
class Dessert:
    name: str
    calories: float
    fat: float
    carbs: float
    protein: float
    sodium: float
    calcium: float
    iron: float


desserts = [
    Dessert("Frozen Yogurt", 159, 6.0, 24, 4.0, 87, 14, 1),
    Dessert("Ice Cream Sandwich", 237, 9.0, 37, 4.3, 129, 8, 1),
    Dessert("Eclair", 262, 16.0, 24, 6.0, 337, 6, 7),
    Dessert("Cupcake", 305, 3.7, 67, 4.3, 413, 3, 8),
    Dessert("Gingerbread", 356, 16.0, 49, 3.9, 327, 7, 16),
    Dessert("Jelly Bean", 375, 0.0, 94, 0.0, 50, 0, 0),
    Dessert("Lollipop", 392, 0.2, 98, 0.0, 38, 0, 2),
    Dessert("Honeycomb", 408, 3.2, 87, 6.5, 562, 0, 45),
    Dessert("Donut", 452, 25.0, 51, 4.9, 326, 2, 22),
    Dessert("Apple Pie", 518, 26.0, 65, 7.0, 54, 12, 6),
    Dessert("Frozen Yougurt with sugar", 168, 6.0, 26, 4.0, 87, 14, 1),
    Dessert("Ice Cream Sandwich with sugar", 246, 9.0, 39, 4.3, 129, 8, 1),
    Dessert("Eclair with sugar", 271, 16.0, 26, 6.0, 337, 6, 7),
    Dessert("Cupcake with sugar", 314, 3.7, 69, 4.3, 413, 3, 8),
    Dessert("Gingerbread with sugar", 345, 16.0, 51, 3.9, 327, 7, 16),
    Dessert("Jelly Bean with sugar", 364, 0.0, 96, 0.0, 50, 0, 0),
    Dessert("Lollipop with sugar", 401, 0.2, 100, 0.0, 38, 0, 2),
    Dessert("Honeycomb with sugar", 417, 3.2, 89, 6.5, 562, 0, 45),
    Dessert("Donut with sugar", 461, 25.0, 53, 4.9, 326, 2, 22),
    Dessert("Apple pie with sugar", 527, 26.0, 67, 7.0, 54, 12, 6),
    Dessert("Frozen yougurt with honey", 223, 6.0, 36, 4.0, 87, 14, 1),
    Dessert("Ice Cream Sandwich with honey", 301, 9.0, 49, 4.3, 129, 8, 1),
    Dessert("Eclair with honey", 326, 16.0, 36, 6.0, 337, 6, 7),
    Dessert("Cupcake with honey", 369, 3.7, 79, 4.3, 413, 3, 8),
    Dessert("Gingerbread with honey", 420, 16.0, 61, 3.9, 327, 7, 16),
    Dessert("Jelly Bean with honey", 439, 0.0, 106, 0.0, 50, 0, 0),
    Dessert("Lollipop with honey", 456, 0.2, 110, 0.0, 38, 0, 2),
    Dessert("Honeycomb with honey", 472, 3.2, 99, 6.5, 562, 0, 45),
    Dessert("Donut with honey", 516, 25.0, 63, 4.9, 326, 2, 22),
    Dessert("Apple pie with honey", 582, 26.0, 77, 7.0, 54, 12, 6),
]


def main(page: ft.Page):
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    sorted_desserts = list(desserts)

    def handle_row_selection_change(e: ft.Event[ft.DataRow]) -> None:
        e.control.selected = not e.control.selected
        e.control.update()

    def sort_column(e: ft.DataColumnSortEvent) -> None:
        sorters = [
            lambda d: d.name.lower(),
            lambda d: d.calories,
            lambda d: d.fat,
            lambda d: d.carbs,
            lambda d: d.protein,
            lambda d: d.sodium,
            lambda d: d.calcium,
            lambda d: d.iron,
        ]
        sorted_desserts.sort(key=sorters[e.column_index], reverse=not e.ascending)
        table.rows = get_data_rows(sorted_desserts)
        table.sort_column_index = e.column_index
        table.sort_ascending = e.ascending
        table.update()

    def get_data_columns() -> list[ft.DataColumn]:
        return [
            ft.DataColumn(
                label=ft.Text("Name"),
                size=ft.DataColumnSize.L,
                on_sort=sort_column,
                heading_row_alignment=ft.MainAxisAlignment.START,
            ),
            ft.DataColumn(
                label=ft.Text("Calories"),
                on_sort=sort_column,
                numeric=True,
                heading_row_alignment=ft.MainAxisAlignment.END,
            ),
            ft.DataColumn(label=ft.Text("Fat"), on_sort=sort_column, numeric=True),
            ft.DataColumn(label=ft.Text("Carbs"), on_sort=sort_column, numeric=True),
            ft.DataColumn(
                label=ft.Text("Protein"),
                on_sort=sort_column,
                numeric=True,
            ),
            ft.DataColumn(label=ft.Text("Sodium"), on_sort=sort_column, numeric=True),
            ft.DataColumn(
                label=ft.Text("Calcium"),
                on_sort=sort_column,
                numeric=True,
            ),
            ft.DataColumn(label=ft.Text("Iron"), on_sort=sort_column, numeric=True),
        ]

    def get_data_rows(items: list) -> list[ft.DataRow]:
        return [
            ft.DataRow(
                height=50,
                on_select_change=handle_row_selection_change,
                cells=[
                    ft.DataCell(content=ft.Text(dessert.name)),
                    ft.DataCell(content=ft.Text(dessert.calories)),
                    ft.DataCell(content=ft.Text(dessert.fat)),
                    ft.DataCell(content=ft.Text(dessert.carbs)),
                    ft.DataCell(content=ft.Text(dessert.protein)),
                    ft.DataCell(content=ft.Text(dessert.sodium)),
                    ft.DataCell(content=ft.Text(dessert.calcium)),
                    ft.DataCell(content=ft.Text(dessert.iron)),
                ],
            )
            for dessert in items
        ]

    table = ft.DataTable(
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        # Keep the checkbox and Name columns in view while scrolling sideways.
        fixed_left_columns=2,
        show_checkbox_column=True,
        column_spacing=0,
        heading_row_color=ft.Colors.SECONDARY_CONTAINER,
        horizontal_margin=12,
        sort_ascending=True,
        bottom_padding=10,
        min_content_width=900,
        on_select_all=lambda: print("All selected"),
        columns=get_data_columns(),
        rows=get_data_rows(sorted_desserts),
    )

    page.add(ft.SafeArea(expand=True, content=table))


if __name__ == "__main__":
    ft.run(main)
