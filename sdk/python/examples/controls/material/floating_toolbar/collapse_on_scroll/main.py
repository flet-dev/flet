import flet as ft


def main(page: ft.Page):
    def handle_scroll(e: ft.OnScrollEvent):
        if e.scroll_delta:
            toolbar.expanded = e.scroll_delta < 0

    toolbar = ft.FloatingToolbar(
        vibrant=True,
        controls=[
            ft.IconButton(ft.Icons.ARCHIVE_OUTLINED, tooltip="Archive"),
            ft.IconButton(ft.Icons.DELETE_OUTLINED, tooltip="Delete"),
            ft.IconButton(ft.Icons.MARK_EMAIL_UNREAD_OUTLINED, tooltip="Mark unread"),
        ],
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.EDIT),
    )
    page.floating_action_button = toolbar
    page.floating_action_button_location = ft.FloatingActionButtonLocation.CENTER_FLOAT
    page.add(
        ft.ListView(
            expand=True,
            on_scroll=handle_scroll,
            controls=[ft.ListTile(title=f"Message {i}") for i in range(1, 51)],
        )
    )


if __name__ == "__main__":
    ft.run(main)
