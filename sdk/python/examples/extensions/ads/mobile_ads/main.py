import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/6300978111",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/2934735716",
}


async def main(page: ft.Page):
    mobile_ads = fta.MobileAds()

    async def handle_sound_change(e: ft.Event[ft.Switch]):
        await mobile_ads.set_muted(not e.control.value)

    async def handle_inspect(e: ft.Event[ft.OutlinedButton]):
        await mobile_ads.open_ad_inspector()

    # Applies to the ads requested after it.
    await mobile_ads.update_request_configuration(
        fta.RequestConfiguration(max_ad_content_rating=fta.MaxAdContentRating.PG)
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Text(f"Ads SDK {await mobile_ads.get_version()}"),
                    ft.Switch(
                        label="Sound in ads",
                        value=True,
                        on_change=handle_sound_change,
                    ),
                    ft.OutlinedButton("Open ad inspector", on_click=handle_inspect),
                    fta.BannerAd(unit_id=UNIT_IDS[page.platform]),
                ]
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
