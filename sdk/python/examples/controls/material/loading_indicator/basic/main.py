import flet as ft


def main(page: ft.Page):
    def handle_slider_change(e: ft.Event[ft.Slider]):
        indicator.value = e.control.value

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.LoadingIndicator(semantics_label="Loading messages"),
                            ft.LoadingIndicator(contained=True),
                            indicator := ft.LoadingIndicator(value=0.5, contained=True),
                        ],
                    ),
                    ft.Slider(value=0.5, width=300, on_change=handle_slider_change),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
