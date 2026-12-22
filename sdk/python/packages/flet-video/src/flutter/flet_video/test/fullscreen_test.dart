import 'dart:async';

import 'package:flet/flet.dart' show setAllowedDeviceOrientations;
import 'package:flet_video/src/utils/fullscreen.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

const _portrait = [
  'DeviceOrientation.portraitUp',
  'DeviceOrientation.portraitDown'
];
const _landscape = [
  'DeviceOrientation.landscapeLeft',
  'DeviceOrientation.landscapeRight'
];

/// A video whose size can be changed, as a player's streams report it.
class _Video {
  _Video([this.width, this.height]);

  int? width;
  int? height;
  final _changes = StreamController<int?>.broadcast();

  /// Enters fullscreen for this video.
  Future<VideoFullscreen> enter() async {
    final fullscreen =
        VideoFullscreen.enter(() => (width, height), [_changes.stream]);
    await fullscreen.entered;
    return fullscreen;
  }

  /// Changes the video's size, as the next item of a playlist does.
  Future<void> resize(int width, int height) async {
    this.width = width;
    this.height = height;
    _changes.add(width);
    _changes.add(height);
    await pumpEventQueue();
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  /// The orientations passed to `SystemChrome.setPreferredOrientations`, in
  /// call order.
  late List<List<String>> preferred;

  setUp(() {
    preferred = [];
    debugDefaultTargetPlatformOverride = TargetPlatform.android;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'SystemChrome.setPreferredOrientations') {
        preferred.add(List<String>.from(call.arguments as List));
      }
      return null;
    });
  });

  tearDown(() async {
    debugDefaultTargetPlatformOverride = null;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, null);
    await setAllowedDeviceOrientations(const []);
  });

  group('Video fullscreen on mobile', () {
    test('follows the size of a video, once known, as it changes', () async {
      final video = _Video();
      final fullscreen = await video.enter();
      expect(preferred, isEmpty);

      await video.resize(1080, 1920);
      await video.resize(1920, 1080);
      await video.resize(1080, 1080);
      expect(preferred, [_portrait, _landscape]);

      await fullscreen.exit();
      expect(preferred.last, isEmpty);
    });

    test('keeps the orientations the app sets while in fullscreen', () async {
      final video = _Video(1920, 1080);
      final fullscreen = await video.enter();
      await setAllowedDeviceOrientations([DeviceOrientation.portraitUp]);

      await video.resize(1080, 1920);
      await fullscreen.exit();
      expect(preferred, [
        _landscape,
        ['DeviceOrientation.portraitUp'],
        ['DeviceOrientation.portraitUp'],
      ]);
    });

    test('lets only the topmost video set the orientation', () async {
      final below = _Video(1920, 1080);
      final top = _Video(1080, 1920);
      final belowFullscreen = await below.enter();
      final topFullscreen = await top.enter();

      await below.resize(1280, 720);
      expect(preferred, [_landscape, _portrait]);

      await topFullscreen.exit();
      expect(preferred, [_landscape, _portrait, _landscape]);

      await belowFullscreen.exit();
      expect(preferred, [_landscape, _portrait, _landscape, <String>[]]);
    });

    test(
        'requests the orientation of a video entered after the app sets its '
        'own', () async {
      final first = await _Video(1920, 1080).enter();
      await setAllowedDeviceOrientations([DeviceOrientation.portraitUp]);

      final second = await _Video(1920, 1080).enter();
      expect(preferred, [
        _landscape,
        ['DeviceOrientation.portraitUp'],
        _landscape,
      ]);

      await second.exit();
      await first.exit();
    });

    test('restores the orientations the app set when the video above exits',
        () async {
      final below = _Video(1080, 1920);
      final belowFullscreen = await below.enter();
      await setAllowedDeviceOrientations([DeviceOrientation.portraitUp]);
      final topFullscreen = await _Video(1920, 1080).enter();

      await topFullscreen.exit();
      expect(preferred, [
        _portrait,
        ['DeviceOrientation.portraitUp'],
        _landscape,
        ['DeviceOrientation.portraitUp'],
      ]);

      await below.resize(1920, 1080);
      expect(preferred, hasLength(4));

      await belowFullscreen.exit();
      expect(preferred.last, ['DeviceOrientation.portraitUp']);
    });
  });

  group('Video fullscreen on desktop', () {
    setUp(() {
      debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(
              const MethodChannel('com.alexmercerind/media_kit_video'),
              (call) async => null);
    });

    tearDown(() {
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(
              const MethodChannel('com.alexmercerind/media_kit_video'), null);
    });

    test('sets no orientation when a video above another exits', () async {
      final belowFullscreen = await _Video(1080, 1920).enter();
      final topFullscreen = await _Video(1920, 1080).enter();

      await topFullscreen.exit();
      await belowFullscreen.exit();
      expect(preferred, isEmpty);
    });
  });
}
