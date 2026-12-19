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
instead. The new event fires when the player first reports a valid index and
when that index changes. Appending an item while the index stays the same
doesn't trigger it. Clearing the playlist resets the index without firing the
event, so the next valid index triggers it again.

Setting `on_track_change` logs a deprecation warning. It still fires on every
playlist update, even when the index stays the same or the playlist is empty.

## Context

`Video` now reports changes to an item's audio, video and subtitle tracks with
[`on_media_tracks_change`][flet_video.Video.on_media_tracks_change]. The name
`on_playlist_index_change` distinguishes playlist navigation from switching
tracks within the same item.

## Migration guide

Switch to `on_playlist_index_change`. Its
[`VideoPlaylistIndexChangeEvent`][flet_video.VideoPlaylistIndexChangeEvent]
provides the integer index in `e.index` instead of `e.data`.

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
