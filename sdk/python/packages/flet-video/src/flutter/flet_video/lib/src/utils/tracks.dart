import 'dart:async';

import 'package:collection/collection.dart';
import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:media_kit/media_kit.dart';

/// The playlist index has its own event. Media selections can change independently.
Iterable<StreamSubscription> listenToTracks(
    Player player, Control control) sync* {
  final stream = player.stream;
  if (control.hasEventHandler('media_tracks_change')) {
    yield stream.tracks
        .listen((_) => control.triggerEvent('media_tracks_change'));
  }
  if (control.hasEventHandler('media_track_change')) {
    yield stream.track
        .listen((_) => control.triggerEvent('media_track_change'));
  }
  if (control.hasEventHandler('subtitle_change')) {
    yield stream.subtitle
        .listen((lines) => control.triggerEvent('subtitle_change', lines));
  }
  if (control.hasEventHandler('audio_devices_change')) {
    yield stream.audioDevices
        .listen((_) => control.triggerEvent('audio_devices_change'));
  }
  if (control.hasEventHandler('audio_device_change')) {
    yield stream.audioDevice.listen(
        (device) => control.triggerEvent('audio_device_change', device.name));
  }
}

/// Only expose track IDs from the player. URI and data IDs can contain source
/// URLs or entire subtitle files and must never be treated as selectable IDs.
Future<dynamic> invokeTrackMethod(
    Player player, String name, dynamic args) async {
  final state = player.state;
  if (name == 'get_subtitle_text') return state.subtitle;
  if (kIsWeb) return name.startsWith('get_') ? [] : false;

  switch (name) {
    case 'get_audio_devices':
      return [
        for (final device in state.audioDevices)
          {
            'name': device.name,
            'description': device.description,
            'selected': device == state.audioDevice,
          }
      ];
    case 'set_audio_device':
      final device =
          state.audioDevices.firstWhereOrNull((d) => d.name == args['name']);
      if (device == null) return false;
      await player.setAudioDevice(device);
      return true;
    case 'set_external_audio_track':
      final uri = args['uri'];
      if (uri is! String || uri.trim().isEmpty) return false;
      await player.setAudioTrack(AudioTrack.uri(uri));
      return true;
    case 'set_subtitle_track':
      if (args['track_id'] == null) {
        await player.setSubtitleTrack(SubtitleTrack.no());
        return true;
      }
  }

  final (tracks, current) = switch (name) {
    'get_audio_tracks' || 'set_audio_track' => (
        state.tracks.audio,
        state.track.audio
      ),
    'get_video_tracks' || 'set_video_track' => (
        state.tracks.video,
        state.track.video
      ),
    'get_subtitle_tracks' || 'set_subtitle_track' => (
        state.tracks.subtitle,
        state.track.subtitle
      ),
    _ => throw ArgumentError.value(name),
  };
  final available = tracks.where((track) =>
      track.id != 'auto' &&
      track.id != 'no' &&
      !(track is AudioTrack && track.uri) &&
      !(track is SubtitleTrack && (track.uri || track.data)));
  if (name.startsWith('get_')) {
    // media_kit keeps "auto" or the external URI as the selection even
    // after mpv has assigned a numeric track ID.
    var selected = current.id;
    final platform = player.platform;
    if (platform is NativePlayer &&
        (selected == "auto" ||
            (current is AudioTrack && current.uri) ||
            (current is SubtitleTrack && (current.uri || current.data)))) {
      final kind = current is AudioTrack
          ? "audio"
          : current is VideoTrack
              ? "video"
              : "sub";
      selected =
          await (platform as dynamic).getProperty("current-tracks/$kind/id");
    }
    return [
      for (final track in available)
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
  final track =
      available.firstWhereOrNull((track) => track.id == args['track_id']);
  if (track is AudioTrack) {
    await player.setAudioTrack(track);
  } else if (track is VideoTrack) {
    await player.setVideoTrack(track);
  } else if (track is SubtitleTrack) {
    await player.setSubtitleTrack(track);
  } else {
    return false;
  }
  return true;
}
