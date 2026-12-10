import flet_shadcn_ui as shad

import flet as ft


def panel(text: str) -> ft.Container:
    """Returns centered, bold panel content that shows `text`."""
    return ft.Container(
        alignment=ft.Alignment.CENTER,
        content=ft.Text(text, weight=ft.FontWeight.W_600),
    )


def main(page: ft.Page):
    """Shows nested resizable panels, with buttons that set the outer split."""
    page.title = "Shadcn Resizable"

    sizes = ft.Text("Sizes: 0.50, 0.50")

    def handle_resize(e: shad.ResizablePanelGroupResizeEvent):
        """Shows the sizes the user dragged the panels to."""
        sizes.value = "Sizes: " + ", ".join(f"{s:.2f}" for s in e.sizes)

    def set_split(left: float, right: float):
        """Sets the sizes of the left and right panels."""
        group.panels[0].size = left
        group.panels[1].size = right
        sizes.value = f"Sizes: {left:.2f}, {right:.2f}"

    group = shad.ResizablePanelGroup(
        width=480,
        height=220,
        show_handle=True,
        on_resize=handle_resize,
        panels=[
            shad.ResizablePanel(size=0.5, min_size=0.2, content=panel("One")),
            shad.ResizablePanel(
                size=0.5,
                min_size=0.2,
                content=shad.ResizablePanelGroup(
                    vertical=True,
                    panels=[
                        shad.ResizablePanel(size=0.3, content=panel("Two")),
                        shad.ResizablePanel(size=0.7, content=panel("Three")),
                    ],
                ),
            ),
        ],
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Container(
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        border_radius=8,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        content=group,
                    ),
                    ft.Row(
                        controls=[
                            ft.Button("80/20", on_click=lambda: set_split(0.8, 0.2)),
                            ft.Button("50/50", on_click=lambda: set_split(0.5, 0.5)),
                            sizes,
                        ],
                    ),
                ],
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
