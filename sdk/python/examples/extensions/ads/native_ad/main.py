import flet as ft
import flet_ads as fta

# Test ad unit IDs
UNIT_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/2247696110",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/3986624511",
}


def main(page: ft.Page):
    articles = [
        ft.ListTile(title=f"Article {i}", subtitle="Something worth reading")
        for i in range(1, 21)
    ]
    ad = fta.NativeAd(
        unit_id=UNIT_IDS[page.platform],
        template_style=fta.NativeAdTemplateStyle(
            template_type=fta.NativeAdTemplateType.SMALL,
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            primary_text_style=fta.NativeAdTemplateTextStyle(
                color=ft.Colors.ON_SURFACE
            ),
            call_to_action_text_style=fta.NativeAdTemplateTextStyle(
                color=ft.Colors.ON_PRIMARY,
                bgcolor=ft.Colors.PRIMARY,
            ),
        ),
        on_error=lambda e: print("No ad:", e.message),
    )

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.ListView(controls=[*articles[:3], ad, *articles[3:]]),
        )
    )


if __name__ == "__main__":
    ft.run(main)
