import flet as ft


def main(page: ft.Page):
    def handle_slider_change(e: ft.Event[ft.Slider]):
        progress_bar.value = e.control.value

    page.add(
        ft.SafeArea(
            content=ft.Column(
                spacing=20,
                controls=[
                    progress_bar := ft.WavyProgressBar(value=0.6, width=400),
                    ft.Slider(value=0.6, width=400, on_change=handle_slider_change),
                    ft.Text("Indeterminate"),
                    ft.WavyProgressBar(width=400),
                    ft.Text("Thicker, with a longer wave"),
                    ft.WavyProgressBar(
                        value=0.6,
                        width=400,
                        stroke_width=8,
                        amplitude=5,
                        wavelength=60,
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
