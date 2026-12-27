import flet as ft


def main(page: ft.Page):
    def handle_send_click(e: ft.Event[ft.SplitButton]):
        message.value = "Sent"

    def handle_item_click(e: ft.Event[ft.PopupMenuItem]):
        message.value = e.control.content

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.SplitButton(
                        content="Send",
                        icon=ft.Icons.SEND,
                        on_click=handle_send_click,
                        items=[
                            ft.PopupMenuItem(
                                "Schedule send",
                                icon=ft.Icons.SCHEDULE,
                                on_click=handle_item_click,
                            ),
                            ft.PopupMenuItem(
                                "Save draft",
                                icon=ft.Icons.DRAFTS,
                                on_click=handle_item_click,
                            ),
                        ],
                    ),
                    message := ft.Text("Not sent"),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
