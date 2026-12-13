import flet as ft
import flet_ads as fta


def main(page: ft.Page):
    page.title = "Rewarded ads"
    rewarded_ids = {
        ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/5224354917",
        ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/1712485313",
    }
    rewarded_interstitial_ids = {
        ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/5354046379",
        ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/6978759866",
    }
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    consent_manager = fta.ConsentManager()
    page.services.append(consent_manager)

    status = ft.Text("Gather consent before loading ads.")
    rewarded_button = ft.OutlinedButton("Watch an ad for a reward", disabled=True)
    rewarded_interstitial_button = ft.OutlinedButton(
        "Continue and watch the rewarded interstitial",
        disabled=True,
    )
    skip_button = ft.TextButton("Skip the rewarded interstitial", disabled=True)
    ads_created = False

    async def prepare_ads(e: ft.Event[ft.OutlinedButton]):
        nonlocal ads_created
        if ads_created:
            status.value = "Ads have already been requested for this session."
            status.update()
            return

        status.value = "Checking consent…"
        status.update()
        try:
            await consent_manager.request_consent_info_update()
            await consent_manager.load_and_show_consent_form_if_required()
            if not await consent_manager.can_request_ads():
                status.value = (
                    "Ads cannot be requested under the current consent state."
                )
                status.update()
                return

            def enable_button(button: ft.OutlinedButton):
                button.disabled = False
                page.update()

            rewarded = fta.RewardedAd(
                unit_id=rewarded_ids[page.platform],
                on_load=lambda _: enable_button(rewarded_button),
                on_error=lambda event: print("Rewarded ad error:", event.data),
                on_reward=lambda event: print("Reward earned:", event.data),
            )
            rewarded_interstitial = fta.RewardedInterstitialAd(
                unit_id=rewarded_interstitial_ids[page.platform],
                on_load=lambda _: enable_button(rewarded_interstitial_button),
                on_error=lambda event: print(
                    "Rewarded interstitial error:", event.data
                ),
                on_reward=lambda event: print("Reward earned:", event.data),
            )
            page.services.extend([rewarded, rewarded_interstitial])
            rewarded_button.on_click = lambda _: page.run_task(rewarded.show)
            rewarded_interstitial_button.on_click = lambda _: page.run_task(
                rewarded_interstitial.show
            )
            skip_button.disabled = False
            status.value = "Consent checked; official Google test ads are loading."
            page.update()
            ads_created = True
        except Exception as ex:
            status.value = f"Consent error: {ex}"
            status.update()

    def skip_interstitial(e: ft.Event[ft.TextButton]):
        status.value = "You skipped the ad; no ad was shown and no reward was granted."
        status.update()

    skip_button.on_click = skip_interstitial

    page.add(
        ft.Column(
            controls=[
                ft.Text(
                    "Rewarded ads are opt-in: the user chooses to watch before show() "
                    "is called."
                ),
                ft.OutlinedButton(
                    "Check consent and load test ads", on_click=prepare_ads
                ),
                status,
                rewarded_button,
                ft.Divider(),
                ft.Text(
                    "Rewarded interstitial: the message below explains the reward and "
                    "offers a skip option before the ad."
                ),
                ft.Text("Continue to receive 10 demo coins, or skip this ad."),
                rewarded_interstitial_button,
                skip_button,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
    )


if __name__ == "__main__":
    ft.run(main)
