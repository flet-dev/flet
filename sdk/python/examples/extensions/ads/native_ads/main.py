import flet as ft
import flet_ads as fta

TEST_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/2247696110",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/3986624511",
}


def main(page: ft.Page):
    page.title = "Native ads"
    status = ft.Text("Gather consent before requesting ads.")
    consent_manager = fta.ConsentManager()
    page.services.append(consent_manager)
    prepare_button = ft.OutlinedButton("Check consent and load test ad")
    requested = False

    async def prepare(e: ft.Event[ft.OutlinedButton]):
        nonlocal requested
        if requested:
            return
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

            native_ad = fta.NativeAd(
                unit_id=TEST_IDS[page.platform],
                width=360,
                height=280,
                template_style=fta.NativeAdTemplateStyle(
                    template_type=fta.NativeAdTemplateType.MEDIUM,
                    corner_radius=12,
                    primary_text_style=fta.NativeAdTemplateTextStyle(
                        size=18,
                        text_color=ft.Colors.BLACK,
                        style=fta.NativeTemplateFontStyle.BOLD,
                    ),
                    call_to_action_text_style=fta.NativeAdTemplateTextStyle(
                        size=14,
                        text_color=ft.Colors.WHITE,
                        bgcolor=ft.Colors.BLUE,
                    ),
                ),
                on_load=lambda _: print("Native test ad loaded"),
                on_error=lambda event: print("Native ad error:", event.data),
            )
            page.add(native_ad)
            status.value = (
                "Consent checked; the official Google native test ad is loading."
            )
            page.update()
            requested = True
        except Exception as ex:
            status.value = f"Consent error: {ex}"
            status.update()
            prepare_button.disabled = False
            prepare_button.update()

    prepare_button.on_click = prepare
    page.add(
        ft.Column(
            controls=[
                ft.Text("Native ads must be clearly distinguishable from app content."),
                prepare_button,
                status,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
    )


if __name__ == "__main__":
    ft.run(main)
