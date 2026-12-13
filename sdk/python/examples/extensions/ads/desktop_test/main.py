"""Try the desktop test ads (run on Windows/macOS/Linux): `flet run main.py`."""

import flet as ft
import flet_ads as fta

BANNER_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/9214589741",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/2435281174",
}
INTERSTITIAL_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/1033173712",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/4411468910",
}
REWARDED_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/5224354917",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/1712485313",
}


def main(page: ft.Page):
    page.title = "Desktop test ads"
    log = ft.Column(scroll=ft.ScrollMode.AUTO, height=200)

    def say(text):
        log.controls.append(ft.Text(text))
        page.update()

    def apply_settings(e=None):
        fta.DesktopTestMode.configure(
            timed=timed.value, use_images=images.value, duration=5
        )

    timed = ft.Switch(label="Timed (closes after 5s)", on_change=apply_settings)
    images = ft.Switch(label="Use images", value=True, on_change=apply_settings)

    interstitial = None
    rewarded = None

    def new_interstitial():
        nonlocal interstitial
        interstitial = fta.InterstitialAd(
            unit_id=INTERSTITIAL_IDS.get(page.platform, "test"),
            on_load=lambda e: say("interstitial loaded"),
            on_open=lambda e: say("interstitial open"),
            on_close=lambda e: (say("interstitial closed"), new_interstitial()),
        )

    def new_rewarded():
        nonlocal rewarded
        rewarded = fta.RewardedAd(
            unit_id=REWARDED_IDS.get(page.platform, "test"),
            on_load=lambda e: say("rewarded loaded"),
            on_reward=lambda e: say(f"REWARD {e.type} x{e.amount}"),
            on_close=lambda e: (say("rewarded closed"), new_rewarded()),
        )

    new_interstitial()
    new_rewarded()

    async def show_interstitial(e):
        await interstitial.show()

    async def show_rewarded(e):
        await rewarded.show()

    page.add(
        ft.Row([timed, images]),
        ft.Row(
            [
                ft.Button("Show interstitial", on_click=show_interstitial),
                ft.Button("Show rewarded", on_click=show_rewarded),
            ]
        ),
        log,
        fta.BannerAd(
            unit_id=BANNER_IDS.get(page.platform, "test"),
            on_load=lambda e: say("banner loaded"),
        ),
    )


ft.run(main)
