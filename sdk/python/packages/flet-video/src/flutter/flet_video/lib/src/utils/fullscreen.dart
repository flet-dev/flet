import 'package:flet/flet.dart';
import 'package:flutter/services.dart';
import 'package:media_kit_video/media_kit_video.dart';

/// Makes the app enter fullscreen for a video of [width] by [height] pixels.
///
/// On Android and iOS, it hides the system bars and restricts the device to
/// the video's orientation, see [setVideoFullscreenOrientation]. On other
/// platforms, it calls [defaultEnterNativeFullscreen].
Future<void> enterVideoFullscreen(int? width, int? height) async {
  if (!isMobilePlatform()) {
    return defaultEnterNativeFullscreen();
  }
  await Future.wait([
    SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky),
    setVideoFullscreenOrientation(width, height),
  ]);
}

/// Restricts the device to the orientation of a video of [width] by [height]
/// pixels: portrait for a video taller than it is wide, landscape for one
/// wider than it is tall.
///
/// The orientations stay as they are when the size is unknown, or the video is
/// square.
Future<void> setVideoFullscreenOrientation(int? width, int? height) async {
  if (width == null || height == null || width == height) {
    return;
  }
  await SystemChrome.setPreferredOrientations(height > width
      ? [DeviceOrientation.portraitUp, DeviceOrientation.portraitDown]
      : [DeviceOrientation.landscapeLeft, DeviceOrientation.landscapeRight]);
}

/// Makes the app exit the fullscreen entered with [enterVideoFullscreen].
///
/// On Android and iOS, it shows the system bars again and restores the
/// orientations the app allows, [allowedDeviceOrientations]. On other
/// platforms, it calls [defaultExitNativeFullscreen].
Future<void> exitVideoFullscreen() async {
  if (!isMobilePlatform()) {
    return defaultExitNativeFullscreen();
  }
  await Future.wait([
    SystemChrome.setEnabledSystemUIMode(SystemUiMode.manual,
        overlays: SystemUiOverlay.values),
    SystemChrome.setPreferredOrientations(allowedDeviceOrientations),
  ]);
}
