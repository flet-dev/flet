import flet as ft
import flet_ads as fta


def main(page: ft.Page):
    page.title = "App Open ads"
    unit_ids = {
        ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/9257395921",
        ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/5575463023",
    }
    status = ft.Text("Consent must be checked before ads are requested.")
    prepare_button = ft.OutlinedButton("Check consent and enable App Open ads")
    consent_manager = fta.ConsentManager()
    page.services.append(consent_manager)

    async def prepare(e: ft.Event[ft.OutlinedButton]):
        prepare_button.disabled = True
        prepare_button.update()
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
                prepare_button.disabled = False
                prepare_button.update()
                return

            app_open = fta.AppOpenAd(
                unit_id=unit_ids[page.platform],
                on_load=lambda _: print("App Open test ad loaded"),
                on_error=lambda event: print("App Open ad error:", event.data),
                on_foreground=lambda _: print("App returned to foreground"),
            )
            page.services.append(app_open)
            prepare_button.disabled = True
            status.value = (
                "Consent checked; an app-open test ad will be shown on a later resume."
            )
            page.update()
        except Exception as ex:
            status.value = f"Consent error: {ex}"
            status.update()
            prepare_button.disabled = False
            prepare_button.update()

    prepare_button.on_click = prepare

    page.add(
        ft.Column(
            controls=[
                ft.Text(
                    "App Open ads are limited to natural launch/resume moments and must"
                    " not obscure other ads or app content."
                ),
                prepare_button,
                status,
            ],
        )
    )


if __name__ == "__main__":
    ft.run(main)
