import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/1033173712",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/4411468910",
}


def main(page: ft.Page):
    async def handle_next_level(e: ft.Event[ft.FilledButton]):
        level.data += 1
        level.value = f"Level {level.data}"
        if ad.data:
            ad.data = False
            await ad.show()

    def handle_load(e: fta.AdLoadEvent[fta.InterstitialAd]):
        ad.data = True

    async def handle_close(e: ft.Event[fta.InterstitialAd]):
        await ad.load()

    ad = fta.InterstitialAd(
        unit_id=UNIT_IDS[page.platform],
        data=False,  # whether an ad is ready
        on_load=handle_load,
        on_close=handle_close,
        on_error=lambda e: print("No ad:", e.message),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    level := ft.Text("Level 1", data=1, size=30),
                    ft.FilledButton("Next level", on_click=handle_next_level),
                ]
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
