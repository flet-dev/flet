import flet as ft


def main(page: ft.Page):
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.DataTable(
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                empty=ft.Text("This table is empty."),
                columns=[
                    ft.DataColumn(label=ft.Text("First name")),
                    ft.DataColumn(label=ft.Text("Last name")),
                    ft.DataColumn(label=ft.Text("Age"), numeric=True),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
