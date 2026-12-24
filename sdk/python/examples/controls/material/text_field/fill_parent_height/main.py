import flet as ft


def main(page: ft.Page):
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.TextField(label="Title"),
                    ft.TextField(
                        label="Journal entry",
                        multiline=True,
                        expand=True,
                        fit_parent_size=True,
                        text_vertical_align=ft.VerticalAlignment.START,
                        align_label_with_hint=True,
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
