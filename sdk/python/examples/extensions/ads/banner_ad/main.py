import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/9214589741",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/2435281174",
}


def main(page: ft.Page):
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                controls=[
                    ft.ListView(
                        expand=True,
                        controls=[ft.ListTile(title=f"Note {i}") for i in range(1, 31)],
                    ),
                    fta.BannerAd(
                        unit_id=UNIT_IDS[page.platform],
                        size=fta.BannerAdSize.ANCHORED_ADAPTIVE,
                        on_error=lambda e: print("No ad:", e.message),
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
