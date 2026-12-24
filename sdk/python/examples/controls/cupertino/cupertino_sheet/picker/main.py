import flet as ft

CITIES = [
    "Amsterdam",
    "Berlin",
    "Buenos Aires",
    "Cairo",
    "Douala",
    "Istanbul",
    "Lagos",
    "Lisbon",
    "London",
    "Nairobi",
    "New York",
    "Paris",
    "Rome",
    "Seoul",
    "Tokyo",
    "Yaoundé",
]


def main(page: ft.Page):
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    def handle_city_click(e: ft.Event[ft.CupertinoListTile]):
        selection.value = f"Selected city: {e.control.data}"
        selection.update()
        page.pop_dialog()

    sheet = ft.CupertinoSheet(
        content=ft.Pagelet(
            appbar=ft.CupertinoAppBar(
                title=ft.Text("Choose a city"),
                leading=ft.CupertinoButton(
                    content="Cancel",
                    padding=0,
                    on_click=lambda: page.pop_dialog(),
                ),
                automatically_imply_leading=False,
            ),
            content=ft.ListView(
                controls=[
                    ft.CupertinoListTile(
                        title=city,
                        data=city,
                        on_click=handle_city_click,
                    )
                    for city in CITIES
                ],
            ),
        ),
    )

    page.add(
        selection := ft.Text("No city selected"),
        ft.CupertinoFilledButton(
            content="Choose a city",
            on_click=lambda: page.show_dialog(sheet),
        ),
    )


if __name__ == "__main__":
    ft.run(main)
