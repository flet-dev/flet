import flet as ft
import flet_ads as fta


def main(page: ft.Page):
    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Text("Match report", size=30),
                    ft.Text("The home team won in the last minute."),
                    fta.AdManagerBannerAd(
                        unit_id="/21775744923/example/adaptive-banner",  # test ID
                        sizes=[
                            fta.BannerAdSize.ANCHORED_ADAPTIVE,
                            fta.BannerAdSize.BANNER,
                            ft.Size(300, 100),
                        ],
                        request=fta.AdManagerAdRequest(
                            custom_targeting={"section": "sports"}
                        ),
                        on_error=lambda e: print("No ad:", e.message),
                    ),
                    ft.Text("Read on for the goals and the line-ups."),
                ],
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
