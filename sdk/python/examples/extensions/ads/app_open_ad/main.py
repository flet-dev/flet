import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/9257395921",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/5575463023",
}


def main(page: ft.Page):
    def handle_change(e: ft.Event[ft.Switch]):
        ad.show_on_foreground = e.control.value
        ad.update()

    ad = fta.AppOpenAd(
        unit_id=UNIT_IDS[page.platform],
        on_error=lambda e: print("No ad:", e.message),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Text("Switch to another app, then come back to see an ad."),
                    ft.Switch(
                        label="Show ads when the app returns",
                        value=True,
                        on_change=handle_change,
                    ),
                ]
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
