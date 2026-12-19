import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/5224354917",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/1712485313",
}


def main(page: ft.Page):
    def handle_load(e: fta.AdLoadEvent[fta.RewardedAd]):
        watch.disabled = False

    def handle_reward(e: fta.AdRewardEvent[fta.RewardedAd]):
        coins.data += e.amount
        coins.value = f"{coins.data} coins"

    async def handle_close(e: ft.Event[fta.RewardedAd]):
        await ad.load()

    async def handle_watch(e: ft.Event[ft.FilledButton]):
        watch.disabled = True
        await ad.show()

    ad = fta.RewardedAd(
        unit_id=UNIT_IDS[page.platform],
        on_load=handle_load,
        on_reward=handle_reward,
        on_close=handle_close,
        on_error=lambda e: print("No ad:", e.message),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    coins := ft.Text("0 coins", data=0, size=30),
                    watch := ft.FilledButton(
                        content="Watch an ad to get coins",
                        icon=ft.Icons.PLAY_CIRCLE,
                        disabled=True,
                        on_click=handle_watch,
                    ),
                ]
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
