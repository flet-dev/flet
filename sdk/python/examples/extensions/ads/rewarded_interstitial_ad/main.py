import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/5354046379",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/6978759866",
}


def main(page: ft.Page):
    def handle_next_level(e: ft.Event[ft.FilledButton]):
        level.data += 1
        level.value = f"Level {level.data}"
        if ad.data:
            page.show_dialog(intro)

    async def handle_watch(e: ft.Event[ft.FilledButton]):
        page.pop_dialog()
        ad.data = False
        await ad.show()

    def handle_load(e: fta.AdLoadEvent[fta.RewardedInterstitialAd]):
        ad.data = True

    def handle_reward(e: fta.AdRewardEvent[fta.RewardedInterstitialAd]):
        coins.data += e.amount
        coins.value = f"{coins.data} coins"

    async def handle_close(e: ft.Event[fta.RewardedInterstitialAd]):
        await ad.load()

    ad = fta.RewardedInterstitialAd(
        unit_id=UNIT_IDS[page.platform],
        data=False,  # whether an ad is ready
        on_load=handle_load,
        on_reward=handle_reward,
        on_close=handle_close,
        on_error=lambda e: print("No ad:", e.message),
    )

    intro = ft.AlertDialog(
        modal=True,
        title="Earn coins",
        content=ft.Text("Watch a short ad to get more coins."),
        actions=[
            ft.TextButton("No thanks", on_click=lambda e: page.pop_dialog()),
            ft.FilledButton("Watch", on_click=handle_watch),
        ],
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    level := ft.Text("Level 1", data=1, size=30),
                    coins := ft.Text("0 coins", data=0),
                    ft.FilledButton("Next level", on_click=handle_next_level),
                ]
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
