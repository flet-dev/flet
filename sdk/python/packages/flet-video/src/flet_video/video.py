"""
Video control definition for the flet-video package.
"""

from dataclasses import field
from typing import Annotated, Optional, Union

import flet as ft
from flet.utils.validation import V
from flet_video.types import (
    AdaptiveVideoControls,
    PlaylistMode,
    VideoAudioDevice,
    VideoAudioDevicesChangeEvent,
    VideoConfiguration,
    VideoControls,
    VideoControlsMode,
    VideoMedia,
    VideoMediaTracksChangeEvent,
    VideoPlaylistIndexChangeEvent,
    VideoSubtitleChangeEvent,
    VideoSubtitleConfiguration,
    VideoSubtitleTrack,
    VideoTrackInfo,
)

__all__ = ["Video"]


@ft.control("Video")
class Video(ft.LayoutControl):
    """
    A control that displays a video from a playlist.
    """

    playlist: list[VideoMedia] = field(default_factory=list)
    """
    A list of `VideoMedia`s representing the video files to be played.
    """

    title: str = "flet-video"
    """
    Defines the name of the underlying window & process for native backend.
    This is visible inside the windows' volume mixer.
    """

    fit: ft.BoxFit = ft.BoxFit.CONTAIN
    """
    The box fit to use for the video.
    """

    fill_color: ft.ColorValue = ft.Colors.BLACK
    """
    Defines the color used to fill the video background.
    """

    wakelock: bool = True
    """
    Whether to acquire wake lock while playing the video.
    When `True`, device's display will not go to standby/sleep while
    the video is playing.
    """

    autoplay: bool = False
    """
    Whether the video should start playing automatically.
    """

    controls: Optional[
        Union[
            VideoControls,
            ft.Control,
            dict[VideoControlsMode, Optional[Union[VideoControls, ft.Control]]],
        ]
    ] = field(default_factory=lambda: AdaptiveVideoControls())
    """
    Controls displayed over the video.

    Set to a :class:`VideoControls` object to use built-in controls, a
    :class:`flet.Control` object to use custom Flet controls, or `None` to hide
    controls.

    To use different controls outside and inside fullscreen, set this property
    to a dictionary keyed by :class:`VideoControlsMode`. The
    :attr:`VideoControlsMode.DEFAULT` value is used when
    :attr:`VideoControlsMode.NORMAL` controls are not provided. If
    :attr:`VideoControlsMode.FULLSCREEN` controls are not provided,
    :attr:`VideoControlsMode.NORMAL` controls are reused before
    falling back to :attr:`VideoControlsMode.DEFAULT`. A mode value of
    `None` hides controls for that mode only.
    """

    fullscreen: Annotated[bool, ft.ClientPolicy.WRITABLE] = False
    """
    Whether the video player is presented in fullscreen mode.

    Set to `True` to enter fullscreen or `False` to exit fullscreen programmatically.

    On Android and iOS, fullscreen turns the device to the video's orientation:
    portrait for a video taller than it is wide, landscape for a wider one. To
    choose the orientations yourself, call
    :meth:`flet.Page.set_allowed_device_orientations` in
    :attr:`on_enter_fullscreen`. Exiting fullscreen restores the orientations
    last set with that method, so reset them in :attr:`on_exit_fullscreen` if
    you changed them only for fullscreen.
    """

    muted: bool = False
    """
    Defines whether the video player should be started in muted state.
    """

    playlist_mode: Optional[PlaylistMode] = None
    """
    Represents the mode of playback for the playlist.
    """

    shuffle_playlist: bool = False
    """
    Defines whether the playlist should be shuffled.
    """

    volume: ft.Number = 100.0
    """
    Defines the volume of the video player.

    Note:
        It's value ranges between `0.0` to `100.0` (inclusive), where `0.0`
        is muted and `100.0` is the maximum volume.
        An exception will be raised if the value is outside this range.

    Raises:
        ValueError: If its value is not between `0.0` and `100.0` (inclusive).
    """

    playback_rate: ft.Number = 1.0
    """
    Defines the playback rate of the video player.
    """

    alignment: ft.Alignment = field(default_factory=lambda: ft.Alignment.CENTER)
    """
    Defines the Alignment of the viewport.
    """

    filter_quality: ft.FilterQuality = ft.FilterQuality.LOW
    """
    Filter quality of the texture used to render the video output.

    Note:
        Android was reported to show blurry images when using
        :attr:`flet.FilterQuality.HIGH`.
        Prefer the usage of :attr:`flet.FilterQuality.MEDIUM`
        on this platform.
    """

    pause_upon_entering_background_mode: bool = True
    """
    Whether to pause the video when application enters background mode.
    """

    resume_upon_entering_foreground_mode: bool = False
    """
    Whether to resume the video when application enters foreground mode.
    Has effect only if :attr:`pause_upon_entering_background_mode` is also set to
    `True`.
    """

    pitch: ft.Number = 1.0
    """
    Defines the relative pitch of the video player.
    """

    configuration: VideoConfiguration = field(
        default_factory=lambda: VideoConfiguration()
    )
    """
    Additional configuration for the video player.
    """

    subtitle_configuration: VideoSubtitleConfiguration = field(
        default_factory=lambda: VideoSubtitleConfiguration()
    )
    """
    Defines the subtitle configuration for the video player.
    """

    subtitle_track: Optional[VideoSubtitleTrack] = None
    """
    Defines the subtitle track for the video player.
    """

    on_load: Optional[ft.ControlEventHandler["Video"]] = None
    """Fires when the video player is initialized and ready for playback."""

    on_enter_fullscreen: Optional[ft.ControlEventHandler["Video"]] = None
    """Fires when the video player enters fullscreen."""

    on_exit_fullscreen: Optional[ft.ControlEventHandler["Video"]] = None
    """Fires when the video player exits fullscreen"""

    on_error: Optional[ft.ControlEventHandler["Video"]] = None
    """
    Fires when an error occurs.

    Event handler argument's :attr:`~flet.Event.data` property contains
    information about the error.
    """

    on_complete: Optional[ft.ControlEventHandler["Video"]] = None
    """Fires when a video player completes."""

    on_track_change: Annotated[
        Optional[ft.ControlEventHandler["Video"]],
        V.deprecated(
            "on_playlist_index_change",
            version="1.2.0",
            delete_version="1.5.0",
            reason="Use on_playlist_index_change instead.",
            docs_reason="Use :attr:`on_playlist_index_change` instead.",
        ),
    ] = None
    """
    Fires when the current playlist item changes.

    Event handler argument's :attr:`~flet.Event.data` property contains
    the new playlist index.
    """

    on_position_change: Optional[ft.ControlEventHandler["Video"]] = None
    """
    Fires when the current playback position changes.

    Event handler argument's :attr:`~flet.Event.data` property contains
    the current position as a :class:`flet.Duration`.
    """

    on_duration_change: Optional[ft.ControlEventHandler["Video"]] = None
    """
    Fires when the current media duration changes.

    Event handler argument's :attr:`~flet.Event.data` property contains
    the current duration as a :class:`flet.Duration`.
    """

    on_playlist_index_change: Optional[
        ft.EventHandler[VideoPlaylistIndexChangeEvent]
    ] = field(default=None, kw_only=True)
    """
    Fires when another item of :attr:`playlist` starts playing.

    Selecting an audio, video or subtitle track doesn't fire this event:
    :attr:`on_media_tracks_change` does.
    """

    on_media_tracks_change: Optional[ft.EventHandler[VideoMediaTracksChangeEvent]] = (
        field(default=None, kw_only=True)
    )
    """
    Fires when the audio, video or subtitle tracks of the current item change, or
    which of them is selected.

    The event lists every track, as :meth:`get_audio_tracks`,
    :meth:`get_video_tracks` and :meth:`get_subtitle_tracks` do.

    Note:
        Not supported on web.
    """

    on_subtitle_change: Optional[ft.EventHandler[VideoSubtitleChangeEvent]] = field(
        default=None, kw_only=True
    )
    """Fires when the subtitle on screen changes."""

    on_audio_devices_change: Optional[ft.EventHandler[VideoAudioDevicesChangeEvent]] = (
        field(default=None, kw_only=True)
    )
    """
    Fires when an audio output is added or removed, or another one is selected.

    Note:
        Not supported on web.
    """

    def before_update(self):
        super().before_update()
        if not (0 <= self.volume <= 100):
            raise ValueError(
                f"volume must be between 0 and 100 inclusive, got {self.volume}"
            )

    async def play(self):
        """Starts playing the video."""
        await self._invoke_method("play")

    async def pause(self):
        """Pauses the video player."""
        await self._invoke_method("pause")

    async def play_or_pause(self):
        """
        Cycles between play and pause states of the video player,
        i.e., plays if paused and pauses if playing.
        """
        await self._invoke_method("play_or_pause")

    async def stop(self):
        """Stops the video player."""
        await self._invoke_method("stop")

    async def next(self):
        """Jumps to the next `VideoMedia` in the :attr:`playlist`."""
        await self._invoke_method("next")

    async def previous(self):
        """Jumps to the previous `VideoMedia` in the :attr:`playlist`."""
        await self._invoke_method("previous")

    async def seek(self, position: ft.DurationValue):
        """
        Seeks the currently playing `VideoMedia` from the
        :attr:`playlist` at the specified `position`.
        """
        await self._invoke_method(
            "seek",
            {"position": position},
        )

    async def jump_to(self, media_index: int):
        """
        Jumps to the `VideoMedia` at the specified `media_index`
        in the :attr:`playlist`.
        """
        if not (-len(self.playlist) <= media_index < len(self.playlist)):
            raise IndexError("media_index is out of range")
        if media_index < 0:
            # dart doesn't support negative indexes
            media_index = len(self.playlist) + media_index
        await self._invoke_method(
            method_name="jump_to",
            arguments={"media_index": media_index},
        )

    async def is_playing(self) -> bool:
        """
        Checks whether the video player is playing.

        Returns:
            `True` if the video player is currently playing, `False` otherwise.
        """
        return await self._invoke_method("is_playing")

    async def is_completed(self) -> bool:
        """
        Checks whether the video player has reached the end of the current media.

        Returns:
            `True` if the video player has reached the end of the currently
                playing media, `False` otherwise.
        """
        return await self._invoke_method("is_completed")

    async def get_audio_tracks(self) -> list[VideoTrackInfo]:
        """
        Lists the audio tracks of the current playlist item.

        Returns:
            The tracks, in the order the player lists them. Empty until the player
                has read them: :attr:`on_media_tracks_change` fires then.

        Note:
            Not supported on web, where it returns an empty list.
        """
        tracks = await self._invoke_method("get_audio_tracks")
        return [VideoTrackInfo(**track) for track in tracks]

    async def set_audio_track(self, track_id: str) -> bool:
        """
        Selects an audio track without changing the playlist item.

        Args:
            track_id: An ID from :meth:`get_audio_tracks`.
                Query again after changing the playlist item.

        Returns:
            `True` if the player was asked to switch, `False` if no audio track
                has this ID. The switch completes after the method returns.

        Note:
            Not supported on web, where it returns `False`.
        """
        return await self._invoke_method("set_audio_track", {"track_id": track_id})

    async def get_video_tracks(self) -> list[VideoTrackInfo]:
        """
        Lists the video tracks of the current playlist item.

        Returns:
            The tracks, in the order the player lists them. Empty until the player
                has read them: :attr:`on_media_tracks_change` fires then.

        Note:
            Not supported on web, where it returns an empty list.
        """
        tracks = await self._invoke_method("get_video_tracks")
        return [VideoTrackInfo(**track) for track in tracks]

    async def set_video_track(self, track_id: str) -> bool:
        """
        Selects a video track without changing the playlist item.

        Args:
            track_id: An ID from :meth:`get_video_tracks`.
                Query again after changing the playlist item.

        Returns:
            `True` if the player was asked to switch, `False` if no video track
                has this ID. The switch completes after the method returns.

        Note:
            Not supported on web, where it returns `False`.
        """
        return await self._invoke_method("set_video_track", {"track_id": track_id})

    async def get_subtitle_tracks(self) -> list[VideoTrackInfo]:
        """
        Lists the subtitle tracks of the current playlist item.

        Returns:
            The tracks, in the order the player lists them. Empty until the player
                has read them: :attr:`on_media_tracks_change` fires then.

        Note:
            Not supported on web, where it returns an empty list.
        """
        tracks = await self._invoke_method("get_subtitle_tracks")
        return [VideoTrackInfo(**track) for track in tracks]

    async def set_subtitle_track(self, track_id: Optional[str]) -> bool:
        """
        Selects a subtitle track without changing the playlist item.

        Args:
            track_id: An ID from :meth:`get_subtitle_tracks`.
                Pass `None` to disable subtitles.
                Query again after changing the playlist item.

        Returns:
            `True` if the player was asked to switch, `False` if no subtitle track
                has this ID. The switch completes after the method returns.

        Note:
            Not supported on web, where it returns `False`.
        """
        return await self._invoke_method("set_subtitle_track", {"track_id": track_id})

    async def set_external_audio_track(self, uri: str) -> bool:
        """
        Requests an external audio track for the current media item.

        Args:
            uri: URL or absolute local file path accessible to the client.

        Returns:
            `True` if the player was asked to load it, `False` if `uri` is empty.
                If it can't be loaded, :attr:`on_error` fires.

        Note:
            Not supported on web, where it returns `False`.
        """
        return await self._invoke_method("set_external_audio_track", {"uri": uri})

    async def get_subtitle_lines(self) -> list[str]:
        """
        Gets the subtitle on screen.

        Returns:
            The lines of the subtitle, without empty ones. Empty when no subtitle
                is shown.
        """
        return await self._invoke_method("get_subtitle_lines")

    async def get_audio_devices(self) -> list[VideoAudioDevice]:
        """
        Lists the audio outputs available to the player.

        Returns:
            The audio outputs, in the order the player lists them.

        Note:
            Not supported on web, where it returns an empty list.
        """
        devices = await self._invoke_method("get_audio_devices")
        return [VideoAudioDevice(**device) for device in devices]

    async def set_audio_device(self, name: str) -> bool:
        """
        Selects the audio output of the player.

        Args:
            name: The name of an output from :meth:`get_audio_devices`.

        Returns:
            `True` if the player was asked to switch, `False` if no output has
                this name.

        Note:
            Not supported on web, where it returns `False`.
        """
        return await self._invoke_method("set_audio_device", {"name": name})

    async def get_duration(self) -> ft.Duration:
        """
        Gets the duration of the current media.

        Returns:
            The duration of the currently playing media.
        """
        return await self._invoke_method("get_duration")

    async def get_current_position(self) -> ft.Duration:
        """
        Gets the playback position in the current media.

        Returns:
            The current position of the currently playing media.
        """
        return await self._invoke_method("get_current_position")

    async def take_screenshot(
        self,
        format: Optional[str] = "image/png",
        include_libass_subtitles: bool = False,
    ) -> Optional[bytes]:
        """
        Captures a screenshot of the current video frame.

        Args:
            format: The image format to return. Supported values are `"image/png"`
                (PNG encoded image), `"image/jpeg"` (JPEG encoded image),
                and `None` (raw BGRA pixel buffer on native backends).
            include_libass_subtitles: Whether to include libass subtitles in the
                screenshot on native backends. This requires libass support in the
                underlying player and is ignored on the web backend.

        Returns:
            Encoded image bytes, or `None` if the current backend cannot capture a
                video frame.

        Raises:
            ValueError: If `format` is not supported.
        """
        supported_formats = ("image/png", "image/jpeg", None)
        if format not in supported_formats:
            raise ValueError(
                f"format must be one of {supported_formats}, got {format!r}"
            )
        return await self._invoke_method(
            "take_screenshot",
            arguments={
                "format": format,
                "include_libass_subtitles": include_libass_subtitles,
            },
        )
