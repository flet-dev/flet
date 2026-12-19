from datetime import datetime

import flet as ft


def main(page: ft.Page):
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    def handle_done(e: ft.Event[ft.CupertinoButton]):
        selection.value = f"Selected date: {date_picker.value:%B %d, %Y}"
        selection.update()
        page.pop_dialog()

    date_picker = ft.CupertinoDatePicker(
        value=datetime.now(),
        date_picker_mode=ft.CupertinoDatePickerMode.DATE,
        expand=True,
    )

    sheet = ft.CupertinoBottomSheet(
        height=260,
        content=ft.Column(
            spacing=0,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.CupertinoButton(
                            content="Cancel",
                            on_click=lambda: page.pop_dialog(),
                        ),
                        ft.CupertinoButton(content="Done", on_click=handle_done),
                    ],
                ),
                date_picker,
            ],
        ),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    selection := ft.Text("No date selected"),
                    ft.CupertinoFilledButton(
                        content="Choose a date",
                        on_click=lambda: page.show_dialog(sheet),
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
