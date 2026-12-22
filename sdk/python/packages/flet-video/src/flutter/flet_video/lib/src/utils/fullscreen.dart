import 'dart:async';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:media_kit_video/media_kit_video.dart';

/// A video shown in fullscreen.
///
/// On Android and iOS, the app hides the system bars while a video is in
/// fullscreen, and restricts the device to the orientation of the topmost
/// one, see [orientationsFor]. That video's size changes, such as the next
/// item of a playlist, change the orientation too, until the app sets its own
/// orientations with [setAllowedDeviceOrientations]. When the topmost video
/// exits, the one below it applies its orientation again, or the orientations
/// the app allows, [allowedDeviceOrientations], if the app set them after
/// that video entered. When the last one exits, the system bars and the
/// orientations the app allows are restored. On other platforms, the app
/// enters fullscreen with [defaultEnterNativeFullscreen] and leaves it with
/// [defaultExitNativeFullscreen] when the last video exits.
class VideoFullscreen {
  VideoFullscreen._(this._size, this._orientationsRevision);

  /// The videos in fullscreen, the topmost last.
  static final List<VideoFullscreen> _open = [];

  /// The orientations last requested for a video in fullscreen, so the same
  /// request isn't sent again.
  static List<DeviceOrientation>? _requested;

  /// The app's [allowedDeviceOrientationsRevision] when [_requested] was
  /// requested. Once the app sets its own orientations, the device may no
  /// longer have [_requested], so the same orientations are requested again.
  static int? _requestedRevision;

  /// Returns the video's current width and height, in pixels.
  final (int?, int?) Function() _size;

  /// The app's [allowedDeviceOrientationsRevision] when the video entered
  /// fullscreen.
  final int _orientationsRevision;

  final List<StreamSubscription<Object?>> _subscriptions = [];

  /// Completes once the app has entered fullscreen for this video.
  late final Future<void> entered;

  /// Enters fullscreen for a video whose current width and height [size]
  /// returns, and whose [sizeChanges] emit when they change.
  ///
  /// The video counts as in fullscreen right away; [entered] completes once
  /// the app has hidden the system bars and set the orientation.
  static VideoFullscreen enter(
      (int?, int?) Function() size, List<Stream<Object?>> sizeChanges) {
    final fullscreen =
        VideoFullscreen._(size, allowedDeviceOrientationsRevision);
    final first = _open.isEmpty;
    _open.add(fullscreen);
    if (!isMobilePlatform()) {
      fullscreen.entered = defaultEnterNativeFullscreen();
      return fullscreen;
    }
    for (final changes in sizeChanges) {
      fullscreen._subscriptions
          .add(changes.listen((_) => fullscreen._applyOrientation()));
    }
    fullscreen.entered = Future.wait([
      if (first)
        SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky),
      fullscreen._applyOrientation(),
    ]);
    return fullscreen;
  }

  /// Exits the fullscreen this video entered.
  Future<void> exit() async {
    for (final subscription in _subscriptions) {
      subscription.cancel();
    }
    _subscriptions.clear();
    if (!_open.remove(this)) {
      return;
    }
    if (_open.isNotEmpty) {
      if (isMobilePlatform()) {
        await _open.last._uncover();
      }
      return;
    }
    _requested = null;
    _requestedRevision = null;
    if (!isMobilePlatform()) {
      return defaultExitNativeFullscreen();
    }
    await Future.wait([
      SystemChrome.setEnabledSystemUIMode(SystemUiMode.manual,
          overlays: SystemUiOverlay.values),
      SystemChrome.setPreferredOrientations(allowedDeviceOrientations),
    ]);
  }

  /// Whether the app has set its own orientations since the video entered
  /// fullscreen, so its size no longer changes the orientation.
  bool get _overridden =>
      allowedDeviceOrientationsRevision != _orientationsRevision;

  /// Restricts the device again to this video's orientation, now that it's
  /// the topmost video in fullscreen, or to the orientations the app allows if
  /// the app has set them since this video entered.
  Future<void> _uncover() =>
      _overridden ? _request(allowedDeviceOrientations) : _applyOrientation();

  /// Restricts the device to the orientation of the video's current size, if
  /// it's the topmost video in fullscreen and the app hasn't set its own
  /// orientations since it entered.
  Future<void> _applyOrientation() async {
    if (_open.isEmpty || _open.last != this || _overridden) {
      return;
    }
    final (width, height) = _size();
    final orientations = orientationsFor(width, height);
    if (orientations != null) {
      await _request(orientations);
    }
  }

  /// Requests [orientations] unless they were the last ones requested and the
  /// app hasn't set its own since.
  static Future<void> _request(List<DeviceOrientation> orientations) async {
    if (listEquals(orientations, _requested) &&
        _requestedRevision == allowedDeviceOrientationsRevision) {
      return;
    }
    _requested = orientations;
    _requestedRevision = allowedDeviceOrientationsRevision;
    await SystemChrome.setPreferredOrientations(orientations);
  }
}

/// Returns the orientations of a video of [width] by [height] pixels: portrait
/// for a video taller than it is wide, landscape for one wider than it is tall.
///
/// Returns `null` when the size is unknown or the video is square, which leaves
/// the orientations as they are.
List<DeviceOrientation>? orientationsFor(int? width, int? height) {
  if (width == null || height == null || width == height) {
    return null;
  }
  return height > width
      ? const [DeviceOrientation.portraitUp, DeviceOrientation.portraitDown]
      : const [
          DeviceOrientation.landscapeLeft,
          DeviceOrientation.landscapeRight
        ];
}
