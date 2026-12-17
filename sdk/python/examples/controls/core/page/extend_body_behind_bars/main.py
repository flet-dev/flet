import flet as ft

TILES = [
    (ft.Icons.LANDSCAPE, ft.Colors.TEAL_400),
    (ft.Icons.SAILING, ft.Colors.BLUE_400),
    (ft.Icons.LOCAL_FLORIST, ft.Colors.PINK_300),
    (ft.Icons.WB_SUNNY, ft.Colors.AMBER_400),
    (ft.Icons.FOREST, ft.Colors.GREEN_400),
    (ft.Icons.NIGHTLIGHT, ft.Colors.INDIGO_400),
]


def main(page: ft.Page):
    page.title = "Extend body behind bars"
    page.padding = 0

    page.appbar = ft.AppBar(
        title=ft.Text("Gallery"),
        bgcolor=ft.Colors.with_opacity(0.6, ft.Colors.SURFACE),
    )
    page.navigation_bar = ft.NavigationBar(
        bgcolor=ft.Colors.with_opacity(0.6, ft.Colors.SURFACE),
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.PHOTO, label="Photos"),
            ft.NavigationBarDestination(icon=ft.Icons.FAVORITE, label="Favorites"),
        ],
    )

    def handle_appbar_switch_change(e: ft.Event[ft.Switch]):
        page.extend_body_behind_appbar = e.control.value

    def handle_bottom_bar_switch_change(e: ft.Event[ft.Switch]):
        page.extend_body_behind_bottom_bar = e.control.value

    page.add(
        ft.ListView(
            expand=True,
            spacing=12,
            controls=[
                ft.Card(
                    margin=ft.Margin.symmetric(horizontal=12),
                    content=ft.Container(
                        padding=12,
                        content=ft.Column(
                            controls=[
                                ft.Switch(
                                    label="Extend body behind app bar",
                                    on_change=handle_appbar_switch_change,
                                ),
                                ft.Switch(
                                    label="Extend body behind navigation bar",
                                    on_change=handle_bottom_bar_switch_change,
                                ),
                            ],
                        ),
                    ),
                ),
                *[
                    ft.Container(
                        height=160,
                        margin=ft.Margin.symmetric(horizontal=12),
                        border_radius=16,
                        bgcolor=color,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(icon, size=64, color=ft.Colors.WHITE),
                    )
                    for icon, color in TILES * 2
                ],
            ],
        )
    )


if __name__ == "__main__":
    ft.run(main)
