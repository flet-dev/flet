import flet as ft


def main(page: ft.Page):
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    messages = ft.Column(tight=True)

    def handle_sheet_dismissal(_: ft.Event[ft.DialogControl]):
        messages.controls.append(ft.Text("Sheet dismissed"))
        messages.update()

    sheet = ft.CupertinoSheet(
        show_drag_handle=True,
        on_dismiss=handle_sheet_dismissal,
        content=ft.SafeArea(
            content=ft.Container(
                padding=ft.Padding.all(20),
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Cupertino sheet", size=20, weight=ft.FontWeight.BOLD),
                        ft.Text("Drag the sheet down or tap Close to dismiss it."),
                        ft.CupertinoButton(
                            on_click=lambda _: page.pop_dialog(),
                            content="Close",
                        ),
                    ],
                ),
            ),
        ),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.CupertinoFilledButton(
                        on_click=lambda _: page.show_dialog(sheet),
                        content="Open CupertinoSheet",
                    ),
                    messages,
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
