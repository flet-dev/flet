import flet as ft
import flet_video as ftv

MEDIA_URL = (
    "https://raw.githubusercontent.com/Matroska-Org/matroska-test-files/"
    "master/test_files/test5.mkv"
)
"""
Elephants Dream, (c) copyright 2006, Blender Foundation / Netherlands Media Art
Institute / www.elephantsdream.org, licensed under CC BY. This copy has a
commentary audio track and subtitles in eight languages.
"""

SUBTITLES_OFF = "off"
"""The key of the subtitle option that turns subtitles off."""


def track_label(track: ftv.VideoTrackInfo) -> str:
    """Names a track by its title, else its language, else its ID."""
    return track.title or track.language or f"Track {track.id}"


def main(page: ft.Page):
    async def select_audio(e: ft.Event[ft.Dropdown]):
        """Plays the audio track picked in the menu."""
        await video.set_audio_track(e.control.value)

    async def select_subtitle(e: ft.Event[ft.Dropdown]):
        """Shows the subtitle track picked in the menu, or none."""
        track_id = e.control.value
        await video.set_subtitle_track(None if track_id == SUBTITLES_OFF else track_id)

    async def select_output(e: ft.Event[ft.Dropdown]):
        """Plays the sound through the output picked in the menu."""
        await video.set_audio_device(e.control.value)

    def show_tracks(e: ftv.VideoMediaTracksChangeEvent):
        """Lists the tracks the player found, with the ones it plays selected."""
        audio.options = [
            ft.DropdownOption(key=track.id, text=track_label(track))
            for track in e.audio
        ]
        audio.value = next((track.id for track in e.audio if track.selected), None)
        subtitles.options = [
            ft.DropdownOption(key=SUBTITLES_OFF, text="Off"),
            *[
                ft.DropdownOption(key=track.id, text=track_label(track))
                for track in e.subtitle
            ],
        ]
        subtitles.value = next(
            (track.id for track in e.subtitle if track.selected), SUBTITLES_OFF
        )

    def show_outputs(e: ftv.VideoAudioDevicesChangeEvent):
        """Lists the audio outputs, with the one the player uses selected."""
        output.options = [
            ft.DropdownOption(key=device.name, text=device.description or device.name)
            for device in e.devices
        ]
        output.value = next(
            (device.name for device in e.devices if device.selected), None
        )

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    video := ftv.Video(
                        expand=True,
                        autoplay=True,
                        playlist=[ftv.VideoMedia(MEDIA_URL)],
                        on_media_tracks_change=show_tracks,
                        on_audio_devices_change=show_outputs,
                    ),
                    ft.Row(
                        wrap=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            audio := ft.Dropdown(
                                label="Audio",
                                width=220,
                                on_select=select_audio,
                            ),
                            subtitles := ft.Dropdown(
                                label="Subtitles",
                                width=220,
                                on_select=select_subtitle,
                            ),
                            output := ft.Dropdown(
                                label="Output",
                                width=220,
                                on_select=select_output,
                            ),
                        ],
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
