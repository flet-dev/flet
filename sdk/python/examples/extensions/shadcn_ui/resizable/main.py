from dataclasses import dataclass

import flet_shadcn_ui as shad

import flet as ft


@dataclass
class Note:
    """A note shown in the list."""

    title: str
    body: str
    edited: str


NOTES = [
    Note("Groceries", "Milk, eggs, bread, coffee beans and rice for Friday.", "Today"),
    Note("Trip to Lisbon", "Book the flights and find a place near Alfama.", "Monday"),
    Note("Book club", "Finish chapters 7 to 9 and bring snacks on Thursday.", "May 2"),
]


def note_view(note: Note) -> ft.Control:
    """Returns the title and text of `note`."""
    return ft.Container(
        padding=16,
        alignment=ft.Alignment.TOP_LEFT,
        content=ft.Column(
            controls=[
                ft.Text(note.title, size=18, weight=ft.FontWeight.W_600),
                ft.Text(note.body),
            ],
        ),
    )


def details_view(note: Note) -> ft.Control:
    """Returns when `note` was edited and how long it is."""
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=16),
        alignment=ft.Alignment.CENTER_LEFT,
        content=ft.Text(
            f"Edited {note.edited} · {len(note.body.split())} words",
            size=12,
            color=ft.Colors.ON_SURFACE_VARIANT,
        ),
    )


def main(page: ft.Page):
    """Shows a notes app with a resizable sidebar that can be hidden."""
    page.title = "Shadcn Resizable"

    def open_note(note: Note):
        """Shows `note` and highlights it in the list."""
        for tile in note_list.controls:
            tile.selected = tile.data is note
        note_panel.content = note_view(note)
        details_panel.content = details_view(note)

    def handle_resize(e: shad.ResizablePanelGroupResizeEvent):
        """Shows only the titles of the notes when the sidebar is narrow."""
        for tile in note_list.controls:
            tile.subtitle.visible = e.sizes[0] >= 0.3

    def toggle_sidebar():
        """Hides or shows the sidebar. The note takes its space meanwhile."""
        sidebar.visible = not sidebar.visible

    note_list = ft.ListView(
        controls=[
            ft.ListTile(
                title=ft.Text(note.title),
                subtitle=ft.Text(note.body, max_lines=1),
                data=note,
                on_click=lambda _, note=note: open_note(note),
            )
            for note in NOTES
        ],
    )
    sidebar = shad.ResizablePanel(size=0.35, min_size=0.2, content=note_list)
    note_panel = shad.ResizablePanel(size=0.75, content=ft.Container())
    details_panel = shad.ResizablePanel(size=0.25, content=ft.Container())
    open_note(NOTES[0])

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    shad.IconButton(
                        icon=shad.LucideIcons.PANEL_LEFT,
                        variant=shad.ButtonVariant.GHOST,
                        tooltip="Toggle sidebar",
                        on_click=toggle_sidebar,
                    ),
                    ft.Container(
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                        border_radius=8,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        content=shad.ResizablePanelGroup(
                            width=560,
                            height=280,
                            show_handle=True,
                            on_resize=handle_resize,
                            panels=[
                                sidebar,
                                shad.ResizablePanel(
                                    size=0.65,
                                    content=shad.ResizablePanelGroup(
                                        vertical=True,
                                        panels=[note_panel, details_panel],
                                    ),
                                ),
                            ],
                        ),
                    ),
                ],
            )
        )
    )


if __name__ == "__main__":
    ft.run(main)
