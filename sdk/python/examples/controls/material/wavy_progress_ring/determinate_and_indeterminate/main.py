import flet as ft


def main(page: ft.Page):
    def handle_slider_change(e: ft.Event[ft.Slider]):
        progress_ring.value = e.control.value

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Row(
                        spacing=20,
                        controls=[
                            progress_ring := ft.WavyProgressRing(value=0.6),
                            ft.WavyProgressRing(),
                            ft.WavyProgressRing(
                                value=0.6,
                                width=96,
                                height=96,
                                stroke_width=8,
                                amplitude=3,
                                wavelength=30,
                            ),
                        ],
                    ),
                    ft.Slider(value=0.6, width=300, on_change=handle_slider_change),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
