import flet as ft


def main(page: ft.Page):
    def handle_view_change(e: ft.Event[ft.ButtonGroup]):
        message.value = f"View: {', '.join(e.control.selected)}"

    def handle_format_change(e: ft.Event[ft.ButtonGroup]):
        message.value = f"Format: {', '.join(sorted(e.control.selected)) or 'none'}"

    def handle_play_click(e: ft.Event[ft.ButtonGroupItem]):
        message.value = "Playing"

    page.add(
        ft.SafeArea(
            content=ft.Column(
                spacing=20,
                controls=[
                    ft.ButtonGroup(
                        size=ft.ButtonSizeVariant.MEDIUM,
                        variant=ft.ButtonVariant.TONAL,
                        items=[
                            ft.ButtonGroupItem(icon=ft.Icons.SKIP_PREVIOUS),
                            ft.ButtonGroupItem(
                                "Play",
                                icon=ft.Icons.PLAY_ARROW,
                                variant=ft.ButtonVariant.FILLED,
                                on_click=handle_play_click,
                            ),
                            ft.ButtonGroupItem(icon=ft.Icons.SKIP_NEXT),
                        ],
                    ),
                    ft.ButtonGroup(
                        connected=True,
                        selectable=True,
                        selected={"day"},
                        on_change=handle_view_change,
                        items=[
                            ft.ButtonGroupItem("Day", value="day"),
                            ft.ButtonGroupItem("Week", value="week"),
                            ft.ButtonGroupItem("Month", value="month"),
                        ],
                    ),
                    ft.ButtonGroup(
                        connected=True,
                        selectable=True,
                        allow_empty_selection=True,
                        allow_multiple_selection=True,
                        variant=ft.ButtonVariant.TONAL,
                        on_change=handle_format_change,
                        items=[
                            ft.ButtonGroupItem(
                                icon=ft.Icons.FORMAT_BOLD,
                                value="bold",
                                tooltip="Bold",
                            ),
                            ft.ButtonGroupItem(
                                icon=ft.Icons.FORMAT_ITALIC,
                                value="italic",
                                tooltip="Italic",
                            ),
                            ft.ButtonGroupItem(
                                icon=ft.Icons.FORMAT_UNDERLINED,
                                value="underline",
                                tooltip="Underline",
                            ),
                        ],
                    ),
                    message := ft.Text("Press a button"),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
