import flet as ft
import flet_ads as fta


def main(page: ft.Page):
    def handle_load(e: fta.AdLoadEvent[fta.AdManagerInterstitialAd]):
        show.disabled = False

    async def handle_show(e: ft.Event[ft.FilledButton]):
        show.disabled = True
        await ad.show()

    async def handle_close(e: ft.Event[fta.AdManagerInterstitialAd]):
        await ad.load()

    ad = fta.AdManagerInterstitialAd(
        unit_id="/21775744923/example/interstitial",  # test ad unit ID
        request=fta.AdManagerAdRequest(custom_targeting={"section": "sports"}),
        on_load=handle_load,
        on_close=handle_close,
        on_error=lambda e: print("No ad:", e.message),
    )

    page.add(
        ft.SafeArea(
            content=(
                show := ft.FilledButton(
                    content="Show an ad",
                    disabled=True,
                    on_click=handle_show,
                )
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
