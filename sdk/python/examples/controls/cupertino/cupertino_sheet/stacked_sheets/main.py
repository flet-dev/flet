import flet as ft


def main(page: ft.Page):
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    def open_sheet(level: int):
        page.show_dialog(
            ft.CupertinoSheet(
                content=ft.SafeArea(
                    content=ft.Column(
                        expand=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                f"Sheet {level}", size=24, weight=ft.FontWeight.BOLD
                            ),
                            ft.Text(
                                "Each new sheet stacks on top of the previous one."
                            ),
                            ft.CupertinoFilledButton(
                                content="Open another sheet",
                                on_click=lambda: open_sheet(level + 1),
                            ),
                            ft.CupertinoButton(
                                content="Close",
                                on_click=lambda: page.pop_dialog(),
                            ),
                        ],
                    )
                )
            )
        )

    page.add(
        ft.CupertinoFilledButton(content="Open sheet", on_click=lambda: open_sheet(1))
    )


if __name__ == "__main__":
    ft.run(main)
