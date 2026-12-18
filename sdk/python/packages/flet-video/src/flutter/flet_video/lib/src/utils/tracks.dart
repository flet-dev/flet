import 'dart:async';
import 'dart:convert';

import 'package:collection/collection.dart';
import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:media_kit/media_kit.dart';

/// The track kinds the API lists, by the names its methods and events use.
const _kinds = ['audio', 'video', 'subtitle'];

/// Subscribes [control]'s track, subtitle and audio output events to [player]'s
/// streams, and returns the subscriptions.
///
/// Each event carries the full current state, so the app doesn't have to ask
/// for it. Track and output events don't fire on web, where the player has
/// neither.
Iterable<StreamSubscription> listenToTracks(
    Player player, Control control) sync* {
  final stream = player.stream;
  if (control.hasEventHandler('subtitle_change')) {
    yield stream.subtitle.listen((lines) => control
        .triggerEvent('subtitle_change', {'lines': _subtitleLines(lines)}));
  }
  if (kIsWeb) return;
  if (control.hasEventHandler('media_tracks_change')) {
    Map<String, List<Map<String, dynamic>>>? sent;
    Future<void> send(_) async {
      final payload = {
        for (final kind in _kinds) kind: await listTracks(player, kind),
      };
      if (const DeepCollectionEquality().equals(payload, sent)) return;
      sent = payload;
      control.triggerEvent('media_tracks_change', payload);
    }

    yield stream.tracks.listen(send);
    yield stream.track.listen(send);
    // mpv picks the tracks of a new item after media_kit reports them, and
    // media_kit keeps `auto` as the selection then. Audio and video
    // parameters change once mpv decodes the tracks it picked.
    yield stream.audioParams.listen(send);
    yield stream.videoParams.listen(send);
  }
  if (control.hasEventHandler('audio_devices_change')) {
    void send(_) => control.triggerEvent(
        'audio_devices_change', {'devices': listAudioDevices(player)});

    yield stream.audioDevices.listen(send);
    yield stream.audioDevice.listen(send);
  }
}

/// Subscribes [control]'s `playlist_index_change` event, and its deprecated
/// `track_change` name, to [player]'s playlist stream.
///
/// The stream also fires when items are added or removed, and reports index 0
/// for an empty playlist. `playlist_index_change` fires only when an item at
/// another index starts playing; `track_change` fires on every update.
/// Returns `null` when [control] handles neither event.
StreamSubscription<Playlist>? listenToPlaylistIndex(
    Player player, Control control) {
  final sendIndex = control.hasEventHandler('playlist_index_change');
  final sendTrack = control.hasEventHandler('track_change');
  if (!sendIndex && !sendTrack) return null;
  int? sent;
  return player.stream.playlist.listen((playlist) {
    final index = playlist.index;
    if (sendTrack) control.triggerEvent('track_change', index);
    if (!sendIndex) return;
    if (playlist.medias.isEmpty) {
      sent = null;
    } else if (index >= 0 && index < playlist.medias.length && index != sent) {
      sent = index;
      control.triggerEvent('playlist_index_change', {'index': index});
    }
  });
}

/// Runs a track, subtitle or audio output method of the `Video` control.
///
/// Track IDs are the player's own. The `auto`, `no`, URI and data entries
/// media_kit adds can hold source URLs or whole subtitle files, so they're
/// never listed or selectable.
Future<dynamic> invokeTrackMethod(
    Player player, String name, dynamic args) async {
  if (name == 'get_subtitle_lines') {
    return _subtitleLines(player.state.subtitle);
  }
  if (kIsWeb) return name.startsWith('get_') ? [] : false;

  switch (name) {
    case 'get_audio_tracks':
      return listTracks(player, 'audio');
    case 'get_video_tracks':
      return listTracks(player, 'video');
    case 'get_subtitle_tracks':
      return listTracks(player, 'subtitle');
    case 'get_audio_devices':
      return listAudioDevices(player);
    case 'set_audio_device':
      final device = player.state.audioDevices
          .firstWhereOrNull((d) => d.name == args['name']);
      if (device == null) return false;
      await player.setAudioDevice(device);
      return true;
    case 'set_external_audio_track':
      final uri = args['uri'];
      if (uri is! String || uri.trim().isEmpty) return false;
      await player.setAudioTrack(AudioTrack.uri(uri));
      return true;
    case 'set_subtitle_track' when args['track_id'] == null:
      await player.setSubtitleTrack(SubtitleTrack.no());
      return true;
  }

  final kind = switch (name) {
    'set_audio_track' => 'audio',
    'set_video_track' => 'video',
    'set_subtitle_track' => 'subtitle',
    _ => throw ArgumentError.value(name, 'name', 'Unknown track method'),
  };
  final track = _selectableTracks(player, kind)
      .firstWhereOrNull((track) => track.id == args['track_id']);
  switch (track) {
    case AudioTrack():
      await player.setAudioTrack(track);
    case VideoTrack():
      await player.setVideoTrack(track);
    case SubtitleTrack():
      await player.setSubtitleTrack(track);
    default:
      return false;
  }
  return true;
}

/// Lists the tracks of [kind] (`audio`, `video` or `subtitle`) of the current
/// item, as `VideoTrackInfo` values.
Future<List<Map<String, dynamic>>> listTracks(
    Player player, String kind) async {
  final selected = await _selectedTrackId(player, kind);
  return [
    for (final track in _selectableTracks(player, kind))
      {
        'id': track.id,
        'title': track.title,
        'language': track.language,
        'selected': track.id == selected,
        'codec': track.codec,
        'is_default': track.isDefault,
        'channels': track.audiochannels ?? track.channelscount,
        'width': track.w,
        'height': track.h,
      }
  ];
}

/// Lists the audio outputs available to [player], as `VideoAudioDevice` values.
List<Map<String, dynamic>> listAudioDevices(Player player) => [
      for (final device in player.state.audioDevices)
        {
          'name': device.name,
          'description': device.description,
          'selected': device == player.state.audioDevice,
        }
    ];

/// The tracks of [kind] a user can select: the ones the media holds, and an
/// external audio track once the player has given it an ID.
Iterable<dynamic> _selectableTracks(Player player, String kind) {
  final tracks = player.state.tracks;
  final Iterable<dynamic> all = switch (kind) {
    'audio' => tracks.audio,
    'video' => tracks.video,
    _ => tracks.subtitle,
  };
  return all.where((track) =>
      track.id != 'auto' &&
      track.id != 'no' &&
      !(track is AudioTrack && track.uri) &&
      !(track is SubtitleTrack && (track.uri || track.data)));
}

/// The ID of the selected track of [kind].
///
/// A native player asks mpv, because media_kit's selection can be stale: it
/// keeps `auto`, or the URI of an external track, after mpv has picked a track
/// with a numeric ID, and keeps a numeric ID after the playlist moves to an
/// item where mpv picked another track. Other players report media_kit's
/// selection.
Future<String?> _selectedTrackId(Player player, String kind) async {
  final platform = player.platform;
  if (platform is! NativePlayer) {
    final track = player.state.track;
    return switch (kind) {
      'audio' => track.audio.id,
      'video' => track.video.id,
      _ => track.subtitle.id,
    };
  }
  final mpvKind = kind == 'subtitle' ? 'sub' : kind;
  try {
    // Called through `dynamic` because the web build's `NativePlayer` stub
    // has no `getProperty`.
    final String id =
        await (platform as dynamic).getProperty('current-tracks/$mpvKind/id');
    // mpv has no such property when no track of this kind is playing.
    return id.isEmpty ? null : id;
  } catch (_) {
    // The player has been disposed.
    return null;
  }
}

/// The lines of the subtitle media_kit reports as [lines], without the empty
/// ones it pads the subtitle with.
///
/// An entry of media_kit's can hold several lines of a cue.
List<String> _subtitleLines(List<String> lines) => [
      for (final line in lines)
        ...const LineSplitter().convert(line).where((line) => line.isNotEmpty)
    ];
