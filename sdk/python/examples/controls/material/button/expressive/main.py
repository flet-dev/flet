import flet as ft


def main(page: ft.Page):
    def handle_toggle_click(e: ft.Event[ft.OutlinedButton]):
        e.control.selected = not e.control.selected

    page.theme = ft.Theme(style_variant=ft.StyleVariant.MATERIAL3_EXPRESSIVE)
    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Row(
                        wrap=True,
                        controls=[
                            ft.FilledButton(
                                size.name,
                                style=ft.ButtonStyle(size_variant=size),
                            )
                            for size in ft.ButtonSizeVariant
                        ],
                    ),
                    ft.Row(
                        wrap=True,
                        controls=[
                            ft.FilledButton(
                                "Square",
                                style=ft.ButtonStyle(
                                    shape_variant=ft.ButtonShapeVariant.SQUARE
                                ),
                            ),
                            ft.OutlinedButton(
                                "Toggle",
                                selected=True,
                                on_click=handle_toggle_click,
                            ),
                            ft.FilledIconButton(
                                ft.Icons.FAVORITE,
                                style=ft.ButtonStyle(
                                    icon_button_width=ft.IconButtonWidthVariant.WIDE
                                ),
                            ),
                            ft.FilledIconButton(
                                ft.Icons.STAR,
                                width=64,
                                height=64,
                                style=ft.ButtonStyle(
                                    shape=ft.MaterialShapeBorder(
                                        shape=ft.MaterialShape.COOKIE_9_SIDED
                                    )
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
