import 'package:flet/flet.dart' show setAllowedDeviceOrientations;
import 'package:flet_video/src/utils/fullscreen.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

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
    test('keeps the orientation of a portrait or landscape video', () async {
      await enterVideoFullscreen(1080, 1920);
      await enterVideoFullscreen(1920, 1080);
      await enterVideoFullscreen(1080, 1080);
      await enterVideoFullscreen(null, null);
      expect(preferred, [
        ['DeviceOrientation.portraitUp', 'DeviceOrientation.portraitDown'],
        ['DeviceOrientation.landscapeLeft', 'DeviceOrientation.landscapeRight'],
      ]);
    });

    test('restores the orientations the app allows on exit', () async {
      await setAllowedDeviceOrientations([DeviceOrientation.portraitUp]);
      await enterVideoFullscreen(1920, 1080);
      await exitVideoFullscreen();
      expect(preferred.last, ['DeviceOrientation.portraitUp']);
    });
  });
}
