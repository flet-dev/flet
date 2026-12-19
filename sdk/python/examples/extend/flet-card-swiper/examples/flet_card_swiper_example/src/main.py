from flet_card_swiper import CardSwiper, SwipeDirection, SwipeEvent

import flet as ft

DESTINATIONS = [
    ("Paris", "France", ft.Icons.LOCATION_CITY, ft.Colors.PINK_300),
    ("Kyoto", "Japan", ft.Icons.TEMPLE_BUDDHIST, ft.Colors.RED_300),
    ("Reykjavík", "Iceland", ft.Icons.LANDSCAPE, ft.Colors.BLUE_300),
    ("Bali", "Indonesia", ft.Icons.BEACH_ACCESS, ft.Colors.TEAL_300),
    ("Zermatt", "Switzerland", ft.Icons.DOWNHILL_SKIING, ft.Colors.INDIGO_300),
    ("Cape Town", "South Africa", ft.Icons.SAILING, ft.Colors.AMBER_400),
]


def destination_card(city: str, country: str, icon: ft.IconData, color: str):
    return ft.Container(
        bgcolor=color,
        border_radius=24,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=96, color=ft.Colors.WHITE),
                ft.Text(
                    city, size=32, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE
                ),
                ft.Text(country, size=18, color=ft.Colors.WHITE),
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Where to next?"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    trip: list[str] = []
    swiped: list[str] = []
    status = ft.Text("Swipe right to keep a destination, left to skip it.")

    def show_trip():
        if len(swiped) == len(DESTINATIONS):
            status.value = f"Your trip: {', '.join(trip) or 'nowhere yet'}"
        else:
            status.value = f"Kept: {', '.join(trip) or 'none yet'}"

    def handle_swipe(e: SwipeEvent):
        city = DESTINATIONS[e.index][0]
        swiped.append(city)
        if e.direction == SwipeDirection.RIGHT:
            trip.append(city)
        show_trip()

    swiper = CardSwiper(
        cards=[destination_card(*d) for d in DESTINATIONS],
        loop=False,
        width=320,
        height=420,
        on_swipe=handle_swipe,
    )

    async def handle_skip():
        await swiper.swipe(SwipeDirection.LEFT)

    async def handle_keep():
        await swiper.swipe(SwipeDirection.RIGHT)

    async def handle_undo():
        if swiped:
            await swiper.undo()
            city = swiped.pop()
            if city in trip:
                trip.remove(city)
            show_trip()

    page.add(
        swiper,
        ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.IconButton(
                    ft.Icons.CLOSE, icon_color=ft.Colors.RED, on_click=handle_skip
                ),
                ft.IconButton(ft.Icons.UNDO, on_click=handle_undo),
                ft.IconButton(
                    ft.Icons.FAVORITE, icon_color=ft.Colors.GREEN, on_click=handle_keep
                ),
            ],
        ),
        status,
    )


ft.run(main)
