import flet as ft


def main(page: ft.Page):
    def handle_item_click(e: ft.Event[ft.FloatingActionButtonMenuItem]):
        message.value = f"New {e.control.content.lower()}"

    page.floating_action_button = ft.FloatingActionButtonMenu(
        items=[
            ft.FloatingActionButtonMenuItem(
                "Document",
                icon=ft.Icons.DESCRIPTION,
                on_click=handle_item_click,
            ),
            ft.FloatingActionButtonMenuItem(
                "Photo",
                icon=ft.Icons.PHOTO,
                on_click=handle_item_click,
            ),
            ft.FloatingActionButtonMenuItem(
                "Folder",
                icon=ft.Icons.FOLDER,
                on_click=handle_item_click,
            ),
        ],
    )
    page.add(ft.SafeArea(content=(message := ft.Text("Press the button to add"))))


if __name__ == "__main__":
    ft.run(main)
