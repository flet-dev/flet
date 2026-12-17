"""Track queries, selections and events on Video."""

import asyncio
from unittest.mock import patch

import pytest

from flet_video import Video, VideoAudioDevice, VideoTrackInfo


@pytest.mark.parametrize("kind", ["audio", "video", "subtitle"])
def test_media_tracks(kind):
    """The same ID can refer to different tracks of each kind."""
    video = Video()
    query = f"get_{kind}_tracks"
    select = f"set_{kind}_track"
    with patch.object(Video, "_invoke_method") as invoke:
        invoke.return_value = [
            {"id": "7", "title": None, "language": "eng", "selected": True},
            {"id": "12", "title": "Other", "language": None, "selected": False},
        ]
        assert asyncio.run(getattr(video, query)()) == [
            VideoTrackInfo("7", None, "eng", True),
            VideoTrackInfo("12", "Other", None, False),
        ]
        invoke.assert_awaited_once_with(query)
        invoke.return_value = []
        assert asyncio.run(getattr(video, query)()) == []
        invoke.return_value = True
        assert asyncio.run(getattr(video, select)("12")) is True
        invoke.assert_awaited_with(select, {"track_id": "12"})
        invoke.return_value = False
        assert asyncio.run(getattr(video, select)("missing")) is False


def test_subtitle_text_and_disable():
    """Preserve subtitle text and send an explicit null to disable subtitles."""
    video = Video()
    with patch.object(Video, "_invoke_method") as invoke:
        invoke.return_value = ["First", "Second"]
        assert asyncio.run(video.get_subtitle_text()) == ["First", "Second"]
        invoke.assert_awaited_once_with("get_subtitle_text")
        invoke.return_value = True
        assert asyncio.run(video.set_subtitle_track(None))
        invoke.assert_awaited_with("set_subtitle_track", {"track_id": None})


def test_audio_output_and_external_audio():
    """Device names and external audio sources use distinct methods."""
    video = Video()
    with patch.object(Video, "_invoke_method") as invoke:
        invoke.return_value = [
            {"name": "auto", "description": "Default", "selected": True}
        ]
        assert asyncio.run(video.get_audio_devices()) == [
            VideoAudioDevice("auto", "Default", True)
        ]
        invoke.assert_awaited_once_with("get_audio_devices")
        invoke.return_value = True
        assert asyncio.run(video.set_audio_device("auto"))
        invoke.assert_awaited_with("set_audio_device", {"name": "auto"})
        assert asyncio.run(video.set_external_audio_track("/audio.m4a"))
        invoke.assert_awaited_with("set_external_audio_track", {"uri": "/audio.m4a"})
