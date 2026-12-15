import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/6300978111",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/2934735716",
}


def main(page: ft.Page):
    page.scroll = ft.ScrollMode.AUTO

    def handle_size_select(e: ft.Event[ft.Dropdown]):
        status.value = "Loading"
        ad.size = fta.BannerAdSize[e.control.value]

    def handle_load(e: fta.AdLoadEvent[fta.BannerAd]):
        status.value = f"Loaded {ad.size.name}"

    def handle_error(e: fta.AdErrorEvent[fta.BannerAd]):
        status.value = f"No ad: {e.message}"

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Dropdown(
                        label="Size",
                        value=fta.BannerAdSize.BANNER.name,
                        on_select=handle_size_select,
                        options=[ft.DropdownOption(s.name) for s in fta.BannerAdSize],
                    ),
                    status := ft.Text("Loading"),
                    ad := fta.BannerAd(
                        unit_id=UNIT_IDS[page.platform],
                        on_load=handle_load,
                        on_error=handle_error,
                    ),
                ],
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
