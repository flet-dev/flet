import 'dart:async';

import 'package:flet/flet.dart' show Control;
import 'package:flet_video/src/utils/tracks.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:media_kit/media_kit.dart';

/// Captures playback requests without starting a platform player.
class _Player extends Fake implements Player {
  @override
  PlatformPlayer? platform;

  @override
  PlayerState state = PlayerState(
    tracks: Tracks(
      audio: [
        AudioTrack.auto(),
        AudioTrack.no(),
        const AudioTrack('7', 'Original', 'jpn', audiochannels: 2),
        AudioTrack.uri('file:///external.aac'),
      ],
      video: const [VideoTrack('7', null, null, w: 320, h: 180)],
      subtitle: [
        SubtitleTrack.data('raw text'),
        SubtitleTrack.uri('file:///external.srt'),
        const SubtitleTrack('7', null, 'eng'),
      ],
    ),
    track: const Track(audio: AudioTrack('7', 'Original', 'jpn')),
    audioDevices: const [AudioDevice('auto', 'Default')],
    subtitle: const ['Hello', ''],
  );

  @override
  final _Streams stream = _Streams();

  Object? selection;

  @override
  Future<void> setAudioTrack(AudioTrack track) async => selection = track;

  @override
  Future<void> setVideoTrack(VideoTrack track) async => selection = track;

  @override
  Future<void> setSubtitleTrack(SubtitleTrack track) async => selection = track;

  @override
  Future<void> setAudioDevice(AudioDevice device) async => selection = device;
}

/// Answers mpv property reads from [properties], as mpv does: with an empty
/// string for a property it doesn't have.
class _NativePlayer extends Fake implements NativePlayer {
  _NativePlayer(this.properties);

  final Map<String, String> properties;

  @override
  Future<String> getProperty(String property,
          {bool waitForInitialization = true}) async =>
      properties[property] ?? '';
}

/// Only subscribed streams may be accessed.
class _Streams extends Fake implements PlayerStream {
  final playlistController = StreamController<Playlist>();

  @override
  Stream<Playlist> get playlist => playlistController.stream;
  @override
  Stream<Tracks> get tracks => Stream.value(const Tracks());
  @override
  Stream<Track> get track => Stream.value(const Track());
  var subtitleLines = ['Hello', ''];

  @override
  Stream<List<String>> get subtitle => Stream.value(subtitleLines);
  @override
  Stream<AudioDevice> get audioDevice => Stream.value(AudioDevice.auto());
  @override
  Stream<List<AudioDevice>> get audioDevices => Stream.value([]);
  @override
  Stream<AudioParams> get audioParams => Stream.value(const AudioParams());
  @override
  Stream<VideoParams> get videoParams => Stream.value(const VideoParams());
}

/// Records only media events.
class _Control extends Fake implements Control {
  /// Handles every event when [handlers] is `null`, else only those.
  _Control([this.handlers]);

  final Set<String>? handlers;
  final events = <String, dynamic>{};
  final counts = <String, int>{};
  final history = <(String, dynamic)>[];

  @override
  bool hasEventHandler(String eventName) =>
      handlers?.contains(eventName) ?? true;

  @override
  void triggerEvent(String eventName, [dynamic data]) {
    events[eventName] = data;
    history.add((eventName, data));
    counts.update(eventName, (count) => count + 1, ifAbsent: () => 1);
  }
}

void main() {
  late _Player player;
  setUp(() => player = _Player());

  test('Only concrete tracks are listed, scoped by kind', () async {
    for (final kind in ['audio', 'video', 'subtitle']) {
      final result =
          await invokeTrackMethod(player, 'get_${kind}_tracks', null);
      expect(result, hasLength(1));
      expect(result.single['id'], '7');
      expect(result.single['selected'], kind == 'audio');
      if (kind == 'audio') expect(result.single['channels'], 2);
      if (kind == 'video') expect(result.single['width'], 320);
    }
  });

  test('Selection never crosses track kinds or interprets IDs as sources',
      () async {
    for (final kind in ['audio', 'video', 'subtitle']) {
      final name = 'set_${kind}_track';
      for (final id in [
        'auto',
        'no',
        'missing',
        'raw text',
        'file:///external.aac'
      ]) {
        expect(
            await invokeTrackMethod(player, name, {'track_id': id}), isFalse);
      }
      expect(await invokeTrackMethod(player, name, {'track_id': '7'}), isTrue);
      expect(
          player.selection,
          switch (kind) {
            'audio' => isA<AudioTrack>(),
            'video' => isA<VideoTrack>(),
            _ => isA<SubtitleTrack>(),
          });
    }
    await invokeTrackMethod(player, 'set_subtitle_track', {'track_id': null});
    expect(player.selection, SubtitleTrack.no());
  });

  test('External audio and output requests are validated separately', () async {
    expect(
        await invokeTrackMethod(
            player, 'set_external_audio_track', {'uri': ' '}),
        isFalse);
    expect(
        await invokeTrackMethod(
            player, 'set_external_audio_track', {'uri': '/a.m4a'}),
        isTrue);
    expect((player.selection as AudioTrack).uri, isTrue);
    expect(
        await invokeTrackMethod(
            player, 'set_audio_device', {'name': 'missing'}),
        isFalse);
    expect(
        await invokeTrackMethod(player, 'set_audio_device', {'name': 'auto'}),
        isTrue);
    expect(player.selection, AudioDevice.auto());
  });

  test('Subtitle lines come without the empty ones', () async {
    expect(
        await invokeTrackMethod(player, 'get_subtitle_lines', null), ['Hello']);
  });

  test('Events carry the full state and never the playlist index', () async {
    final control = _Control();
    final subscriptions = listenToTracks(player, control).toList();
    await Future<void>.delayed(Duration.zero);
    expect(control.events.keys,
        {'media_tracks_change', 'subtitle_change', 'audio_devices_change'});

    // Four streams fired, and the tracks didn't change between them.
    expect(control.counts['media_tracks_change'], 1);
    final tracks = control.events['media_tracks_change'];
    expect([
      for (final kind in ['audio', 'video', 'subtitle']) tracks[kind]
    ], everyElement(hasLength(1)));
    expect(tracks['audio'].single['selected'], isTrue);
    expect(control.events['subtitle_change'], {
      'lines': ['Hello']
    });
    expect(control.events['audio_devices_change'], {
      'devices': [
        {'name': 'auto', 'description': 'Default', 'selected': true}
      ]
    });
    for (final subscription in subscriptions) {
      await subscription.cancel();
    }
  });

  test('A native player is asked for the selection after the item changes',
      () async {
    // media_kit keeps audio track 2 of the previous item as the selection,
    // while mpv plays the only audio track of the current one.
    player.platform = _NativePlayer({'current-tracks/audio/id': '1'});
    player.state = player.state.copyWith(
      tracks: Tracks(
        audio: [
          AudioTrack.auto(),
          AudioTrack.no(),
          const AudioTrack('1', null, null),
        ],
        video: player.state.tracks.video,
        subtitle: player.state.tracks.subtitle,
      ),
      track: const Track(audio: AudioTrack('2', null, null)),
    );

    final audio = await invokeTrackMethod(player, 'get_audio_tracks', null);
    expect(audio.single['selected'], isTrue);

    final control = _Control({'media_tracks_change'});
    final subscriptions = listenToTracks(player, control).toList();
    await Future<void>.delayed(Duration.zero);
    final tracks = control.events['media_tracks_change'];
    expect(tracks['audio'].single['selected'], isTrue);
    // mpv plays no video or subtitle track.
    expect(tracks['video'].single['selected'], isFalse);
    expect(tracks['subtitle'].single['selected'], isFalse);
    for (final subscription in subscriptions) {
      await subscription.cancel();
    }
  });

  test('Multiline subtitle cues are split into lines', () async {
    // The subtitle stream carries the lines of the cue on screen.
    final cue = ['Line one\nLine two', 'Line three\r\n', ''];
    final expected = ['Line one', 'Line two', 'Line three'];
    player.state = player.state.copyWith(subtitle: cue);
    expect(
        await invokeTrackMethod(player, 'get_subtitle_lines', null), expected);

    player.stream.subtitleLines = cue;
    final control = _Control({'subtitle_change'});
    final subscriptions = listenToTracks(player, control).toList();
    await Future<void>.delayed(Duration.zero);
    expect(control.events['subtitle_change'], {'lines': expected});
    for (final subscription in subscriptions) {
      await subscription.cancel();
    }
  });

  test('The playlist index event fires only when another item plays', () async {
    final control = _Control({'playlist_index_change', 'track_change'});
    final subscription = listenToPlaylistIndex(player, control);
    expect(
        listenToPlaylistIndex(player, _Control({'position_change'})), isNull);

    final a = Media('file:///a.mkv');
    final b = Media('file:///b.mkv');
    for (final playlist in [
      const Playlist([]), // An empty playlist is opened.
      Playlist([a]), // An item is added and plays.
      Playlist([a, b]), // Another one is added while the first plays.
      Playlist([a, b], index: 1), // The second one plays.
      Playlist([a, b], index: 1), // The same state is reported again.
      const Playlist([]), // The playlist is emptied...
      Playlist([b]), // ...and an item plays at the index played before.
    ]) {
      player.stream.playlistController.add(playlist);
    }
    await Future<void>.delayed(Duration.zero);

    List<dynamic> sent(String event) => [
          for (final (name, data) in control.history)
            if (name == event) data
        ];
    expect(sent('playlist_index_change'), [
      {'index': 0},
      {'index': 1},
      {'index': 0},
    ]);
    // The deprecated event reports every playlist update.
    expect(sent('track_change'), [0, 0, 0, 1, 1, 0, 0]);
    await subscription?.cancel();
  });
}
