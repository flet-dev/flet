import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/1033173712",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/4411468910",
}


def main(page: ft.Page):
    async def update_count():
        count = await preloader.get_available_count()
        status.value = f"{count} of {preloader.buffer_size} ads ready"
        show.disabled = count == 0

    async def handle_show(e: ft.Event[ft.FilledButton]):
        await preloader.show()
        await update_count()

    preloader = fta.AdPreloader(
        ad_format=fta.PreloadAdFormat.INTERSTITIAL,
        unit_id=UNIT_IDS[page.platform],
        buffer_size=2,
        on_load=update_count,
        on_error=lambda e: print("No ad:", e.message),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    status := ft.Text("Loading ads"),
                    show := ft.FilledButton(
                        content="Show an ad",
                        disabled=True,
                        on_click=handle_show,
                    ),
                ]
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
