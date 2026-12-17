import 'package:flet/flet.dart' show Control;
import 'package:flet_video/src/utils/tracks.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:media_kit/media_kit.dart';

/// Captures playback requests without starting a platform player.
class _Player extends Fake implements Player {
  @override
  PlatformPlayer? get platform => null;

  @override
  final state = PlayerState(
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
  final stream = _Streams();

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

/// Only subscribed streams may be accessed.
class _Streams extends Fake implements PlayerStream {
  @override
  Stream<Tracks> get tracks => Stream.value(const Tracks());
  @override
  Stream<Track> get track => Stream.value(const Track());
  @override
  Stream<List<String>> get subtitle => Stream.value(['Hello', '']);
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
  final events = <String, dynamic>{};
  final counts = <String, int>{};

  @override
  bool hasEventHandler(String eventName) => true;

  @override
  void triggerEvent(String eventName, [dynamic data]) {
    events[eventName] = data;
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
}
