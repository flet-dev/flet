---
title: "Video: on_track_change is now on_playlist_index_change"
---

# `Video`: `on_track_change` is now `on_playlist_index_change`

:::note
This guide is accurate as of Flet 1.2.0. Later releases might add new APIs or
additional migration paths.

The [breaking changes and deprecations index](../index.md) lists the guides created for each release.
:::

## Summary

[`Video.on_track_change`][flet_video.Video.on_track_change] is deprecated. Use
[`Video.on_playlist_index_change`][flet_video.Video.on_playlist_index_change]
instead. It fires at the same moments, and its
[`VideoPlaylistIndexChangeEvent`][flet_video.VideoPlaylistIndexChangeEvent] has
the index of the playlist item in its `index` field, as an `int`.

Setting `on_track_change` logs a deprecation warning. It still fires, with the
index in `e.data`.

## Context

`on_track_change` fires when another item of the playlist plays. `Video` can now
also list and switch the audio, video and subtitle tracks of an item, and reports
changes to those with
[`on_media_tracks_change`][flet_video.Video.on_media_tracks_change]. With both
events, "track" would mean two different things, so the playlist event is named
after what it reports.

## Migration guide

Rename the handler, and read the index from `e.index` instead of `e.data`.

Before:

```python
def handle_track_change(e: ft.Event[ftv.Video]):
    print(f"Playing item {e.data}")

video = ftv.Video(playlist=playlist, on_track_change=handle_track_change)
```

After:

```python
def handle_playlist_index_change(e: ftv.VideoPlaylistIndexChangeEvent):
    print(f"Playing item {e.index}")

video = ftv.Video(
    playlist=playlist, on_playlist_index_change=handle_playlist_index_change
)
```

## Timeline

- Deprecated in: `1.2.0`
- Removal in: `1.5.0`

## References

- Pull request: [#7222](https://github.com/flet-dev/flet/pull/7222)
- Docs: [`Video`][flet_video.Video],
  [`Video.on_playlist_index_change`][flet_video.Video.on_playlist_index_change]
- Release notes: [Flet 1.2.0](../../release-notes.md)
