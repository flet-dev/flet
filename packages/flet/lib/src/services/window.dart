import 'dart:async';
import 'dart:ui';

import 'package:flutter/widgets.dart';
import 'package:window_manager/window_manager.dart';

import '../flet_backend.dart';
import '../flet_service.dart';
import '../models/window_state.dart';
import '../utils/alignment.dart';
import '../utils/colors.dart';
import '../utils/desktop.dart';
import '../utils/numbers.dart';
import '../utils/platform.dart';
import '../utils/theme.dart';
import '../utils/window.dart';

class WindowService extends FletService with WindowListener {
  final Completer<void> _initWindowStateCompleter = Completer<void>();
  Future<void> _pendingWindowUpdate = Future.value();
  bool _updateScheduled = false;
  String? _title;
  Color? _bgColor;
  double? _width;
  double? _height;
  double? _minWidth;
  double? _minHeight;
  double? _maxWidth;
  double? _maxHeight;
  double? _top;
  double? _left;
  double? _opacity;
  double? _aspectRatio;
  Brightness? _brightness;
  bool? _minimizable;
  bool? _maximizable;
  bool? _fullScreen;
  bool? _movable;
  bool? _resizable;
  bool? _alwaysOnTop;
  bool? _alwaysOnBottom;
  bool? _preventClose;
  bool? _minimized;
  bool? _maximized;
  Alignment? _alignment;
  String? _badgeLabel;
  String? _icon;
  bool? _hasShadow;
  bool? _visible;
  bool? _focused;
  bool? _frameless;
  bool? _titleBarHidden;
  bool? _titleBarButtonsHidden;
  bool? _skipTaskBar;
  double? _progressBar;
  bool? _ignoreMouseEvents;
  Alignment? _deferredAlignmentOnShow;
  bool _deferredCenterOnShow = false;
  bool _isClosing = false;
  bool _applyingDeferredPlacement = false;
  bool _listenersAttached = false;
  AppLifecycleListener? _appExitListener;

  WindowService({required super.control});

  @override
  void init() {
    super.init();
    if (!isDesktopPlatform()) {
      return;
    }
    debugPrint("WindowService(${control.id}).init");
    if (isMacOSDesktop() && control.backend.controlId == null) {
      _appExitListener =
          AppLifecycleListener(onExitRequested: _onAppExitRequested);
    }
    _initWindowState();
  }

  Future<void> _initWindowState() async {
    try {
      final windowState = await getWindowState();
      _cacheWindowState(windowState);

      if (!_listenersAttached) {
        windowManager.addListener(this);
        control.addInvokeMethodListener(_invokeMethod);
        control.parent?.addListener(_onPageChanged);
        _listenersAttached = true;
      }

      if (!_initWindowStateCompleter.isCompleted) {
        _initWindowStateCompleter.complete();
      }

      _scheduleWindowUpdate();
    } catch (e) {
      debugPrint("Error initializing window state: $e");
    }
  }

  @override
  void update() {
    if (!isDesktopPlatform()) {
      return;
    }
    _scheduleWindowUpdate();
  }

  void _onPageChanged() {
    if (!isDesktopPlatform()) {
      return;
    }
    final title = control.parent?.getString("title");
    if (title != null && title != _title) {
      _scheduleWindowUpdate();
    }
  }

  void _scheduleWindowUpdate() {
    // Coalesce calls that land before the previously-scheduled run has
    // actually started: both `update()` (the Window control's own patch)
    // and `_onPageChanged()` (a title change on the *page*, a different
    // control) call this method, and a single patch that changes both the
    // window and the title fires both — `_updateWindow` re-reads every
    // property live from `control`/`parent` when it runs, so a second run
    // queued back-to-back before the first even starts would just re-apply
    // the same already-current values. Without this, two runs execute in
    // sequence for one patch, and if the first starts an animated native
    // operation (e.g. macOS NSWindow.zoom for maximize/unmaximize), the
    // second can reissue that same call while it's still animating —
    // zoom: toggles, so a single `maximized = true` can silently animate
    // back to unmaximized right after being applied.
    if (_updateScheduled) {
      return;
    }
    _updateScheduled = true;
    _pendingWindowUpdate = _pendingWindowUpdate.catchError((_) {}).then((_) {
      _updateScheduled = false;
      if (_initWindowStateCompleter.isCompleted) {
        return _updateWindow(control.backend);
      }
      return _initWindowStateCompleter.future
          .then((_) => _updateWindow(control.backend));
    });
  }

  bool _shouldDeferPlacementUntilShow() {
    return isLinuxDesktop() && (_visible == null || _visible == false);
  }

  void _cacheWindowState(WindowState state) {
    _width = state.width;
    _height = state.height;
    _top = state.top;
    _left = state.left;
    _opacity = state.opacity;
    _minimizable = state.minimizable;
    _maximizable = state.maximizable;
    _fullScreen = state.fullScreen;
    _resizable = state.resizable;
    _alwaysOnTop = state.alwaysOnTop;
    _preventClose = state.preventClose;
    _minimized = state.minimized;
    _maximized = state.maximized;
    _visible = state.visible;
    _focused = state.focused;
    _skipTaskBar = state.skipTaskBar;
  }

  WindowState _snapshotWindowState({bool? visible, bool? focused}) {
    return WindowState(
      maximized: _maximized ?? false,
      minimized: _minimized ?? false,
      fullScreen: _fullScreen ?? false,
      alwaysOnTop: _alwaysOnTop ?? false,
      focused: focused ?? _focused ?? false,
      visible: visible ?? _visible ?? false,
      minimizable: _minimizable ?? true,
      maximizable: _maximizable ?? true,
      resizable: _resizable ?? true,
      preventClose: _preventClose ?? false,
      skipTaskBar: _skipTaskBar ?? false,
      width: _width ?? 0,
      height: _height ?? 0,
      top: _top ?? 0,
      left: _left ?? 0,
      opacity: _opacity ?? 1,
    );
  }

  Future<void> _applyDeferredPlacementAfterShow() async {
    if (!isLinuxDesktop() ||
        _applyingDeferredPlacement ||
        (_deferredAlignmentOnShow == null && !_deferredCenterOnShow)) {
      return;
    }

    _applyingDeferredPlacement = true;
    final deferredAlignment = _deferredAlignmentOnShow;
    final deferredCenter = _deferredCenterOnShow;
    _deferredAlignmentOnShow = null;
    _deferredCenterOnShow = false;

    try {
      if (deferredAlignment != null) {
        await setWindowAlignment(deferredAlignment, false);
      }
      if (deferredCenter) {
        await centerWindow();
      }
    } catch (e) {
      debugPrint("Error applying deferred window placement: $e");
    } finally {
      _applyingDeferredPlacement = false;
    }
  }

  Future<void> _updateWindow(FletBackend backend) async {
    if (!isDesktopPlatform()) {
      return;
    }
    try {
      var parent = control.parent;
      if (parent == null) {
        return;
      }
      var title = parent.getString("title");
      var bgColor = control.getColor("bgcolor", null);
      var width = control.getDouble("width");
      var height = control.getDouble("height");
      var minWidth = control.getDouble("min_width");
      var minHeight = control.getDouble("min_height");
      var maxWidth = control.getDouble("max_width");
      var maxHeight = control.getDouble("max_height");
      var top = control.getDouble("top");
      var left = control.getDouble("left");
      var fullScreen = control.getBool("full_screen");
      var minimized = control.getBool("minimized");
      var maximized = control.getBool("maximized");
      var alignment = control.getAlignment("alignment");
      var badgeLabel = control.getString("badge_label");
      var icon = control.getString("icon");
      var hasShadow = control.getBool("shadow");
      var opacity = control.getDouble("opacity");
      var aspectRatio = control.getDouble("aspect_ratio");
      var brightness = control.getBrightness("brightness");
      var minimizable = control.getBool("minimizable");
      var maximizable = control.getBool("maximizable");
      var alwaysOnTop = control.getBool("always_on_top");
      var alwaysOnBottom = control.getBool("always_on_bottom");
      var resizable = control.getBool("resizable");
      var movable = control.getBool("movable");
      var preventClose = control.getBool("prevent_close");
      var titleBarHidden = control.getBool("title_bar_hidden");
      var titleBarButtonsHidden =
          control.getBool("title_bar_buttons_hidden", false)!;
      var visible = control.getBool("visible");
      var focused = control.getBool("focused");
      var skipTaskBar = control.getBool("skip_task_bar");
      var frameless = control.getBool("frameless");
      var progressBar = control.getDouble("progress_bar");
      var ignoreMouseEvents = control.getBool("ignore_mouse_events");

      if (title != null && title != _title) {
        await setWindowTitle(title);
        _title = title;
      }

      if (bgColor != null && bgColor != _bgColor) {
        await setWindowBackgroundColor(bgColor);
        _bgColor = bgColor;
      }

      if ((width != null || height != null) &&
          (width != _width || height != _height) &&
          fullScreen != true &&
          (!isMacOSDesktop() ||
              (isMacOSDesktop() && maximized != true && minimized != true))) {
        await setWindowSize(width, height);
        _width = width;
        _height = height;
      }

      if (minWidth != _minWidth || minHeight != _minHeight) {
        await setWindowMinSize(minWidth, minHeight);
        _minWidth = minWidth;
        _minHeight = minHeight;
      }

      if (maxWidth != _maxWidth || maxHeight != _maxHeight) {
        await setWindowMaxSize(maxWidth, maxHeight);
        _maxWidth = maxWidth;
        _maxHeight = maxHeight;
      }

      if ((top != null || left != null) &&
          (top != _top || left != _left) &&
          fullScreen != true &&
          (!isMacOSDesktop() ||
              (isMacOSDesktop() && maximized != true && minimized != true))) {
        await setWindowPosition(top, left);
        _top = top;
        _left = left;
      }

      if (opacity != null && opacity != _opacity) {
        await setWindowOpacity(opacity);
        _opacity = opacity;
      }

      if (aspectRatio != null && aspectRatio != _aspectRatio) {
        await setWindowAspectRatio(aspectRatio);
        _aspectRatio = aspectRatio;
      }

      if (brightness != null && brightness != _brightness) {
        await setWindowBrightness(brightness);
        _brightness = brightness;
      }

      if (minimizable != null && minimizable != _minimizable) {
        await setWindowMinimizability(minimizable);
        _minimizable = minimizable;
      }

      if (minimized != _minimized) {
        if (minimized == true) {
          await minimizeWindow();
        } else if (minimized == false && maximized != true) {
          await restoreWindow();
        }
        _minimized = minimized;
      }

      if (maximizable != null && maximizable != _maximizable) {
        await setWindowMaximizability(maximizable);
        _maximizable = maximizable;
      }

      if (maximized != _maximized) {
        if (maximized == true) {
          await maximizeWindow();
        } else if (maximized == false) {
          await unmaximizeWindow();
        }
        _maximized = maximized;
      }

      if (alignment != null && alignment != _alignment) {
        if (_shouldDeferPlacementUntilShow()) {
          _deferredAlignmentOnShow = alignment;
        } else {
          await setWindowAlignment(alignment);
          _deferredAlignmentOnShow = null;
        }
        _alignment = alignment;
      }

      if (badgeLabel != null && badgeLabel != _badgeLabel) {
        await setWindowBadgeLabel(badgeLabel);
        _badgeLabel = badgeLabel;
      }

      if (icon != null && icon != _icon) {
        var iconAssetSrc = backend.getAssetSource(icon);
        await setWindowIcon(iconAssetSrc.path);
        _icon = icon;
      }

      if (hasShadow != null && hasShadow != _hasShadow) {
        await setWindowShadow(hasShadow);
        _hasShadow = hasShadow;
      }

      if (resizable != null && resizable != _resizable) {
        await setWindowResizability(resizable);
        _resizable = resizable;
      }

      if (movable != null && movable != _movable) {
        await setWindowMovability(movable);
        _movable = movable;
      }

      if (fullScreen != null && fullScreen != _fullScreen) {
        await setWindowFullScreen(fullScreen);
        _fullScreen = fullScreen;
      }

      if (alwaysOnTop != null && alwaysOnTop != _alwaysOnTop) {
        await setWindowAlwaysOnTop(alwaysOnTop);
        _alwaysOnTop = alwaysOnTop;
      }

      if (alwaysOnBottom != null && alwaysOnBottom != _alwaysOnBottom) {
        await setWindowAlwaysOnBottom(alwaysOnBottom);
        _alwaysOnBottom = alwaysOnBottom;
      }

      if (preventClose != null && preventClose != _preventClose) {
        await setWindowPreventClose(preventClose);
        _preventClose = preventClose;
      }

      final effectiveTitleBarHidden =
          titleBarHidden ?? _titleBarHidden ?? false;
      if (effectiveTitleBarHidden != _titleBarHidden ||
          titleBarButtonsHidden != _titleBarButtonsHidden) {
        await setWindowTitleBarVisibility(
            effectiveTitleBarHidden, titleBarButtonsHidden);
        _titleBarHidden = effectiveTitleBarHidden;
        _titleBarButtonsHidden = titleBarButtonsHidden;
      }

      if (visible != null && visible != _visible) {
        if (visible == true) {
          await showWindow();
        } else {
          await hideWindow();
        }
        _visible = visible;
      }

      if (focused != null && focused != _focused) {
        if (focused == true) {
          await focusWindow();
        } else {
          await blurWindow();
        }
        _focused = focused;
      }

      if (frameless != null && frameless != _frameless) {
        if (frameless) {
          await setWindowFrameless();
        } else {
          // Restore non-frameless window chrome using cached state
          await setWindowTitleBarVisibility(
            _titleBarHidden ?? false,
            _titleBarButtonsHidden ?? false,
          );
        }
        _frameless = frameless;
      }

      if (progressBar != _progressBar) {
        // window_manager uses -1 to clear the native progress indicator.
        await setWindowProgressBar(progressBar ?? -1);
        _progressBar = progressBar;
      }

      if (skipTaskBar != null && skipTaskBar != _skipTaskBar) {
        await setWindowSkipTaskBar(skipTaskBar);
        _skipTaskBar = skipTaskBar;
      }

      if (ignoreMouseEvents != null &&
          ignoreMouseEvents != _ignoreMouseEvents) {
        await setIgnoreMouseEvents(ignoreMouseEvents);
        _ignoreMouseEvents = ignoreMouseEvents;
      }
    } catch (e) {
      debugPrint("Error updating window: $e");
    }
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "wait_until_ready_to_show":
        await waitUntilReadyToShow();
        break;
      case "to_front":
        windowToFront();
        break;
      case "center":
        await _pendingWindowUpdate;
        if (_shouldDeferPlacementUntilShow()) {
          _deferredAlignmentOnShow = null;
          _deferredCenterOnShow = true;
        } else {
          await centerWindow();
        }
        break;
      case "close":
        await closeWindow();
        break;
      case "destroy":
        _isClosing = true;
        await destroyWindow();
        break;
      case "start_dragging":
        await startDraggingWindow();
        break;
      case "start_resizing":
        var edge = parseWindowResizeEdge(args["edge"]);
        if (edge != null) {
          await startResizingWindow(edge);
        }
        break;
      default:
        throw Exception("Unknown method Window.$name");
    }
  }

  @override
  void dispose() {
    _appExitListener?.dispose();
    _appExitListener = null;
    if (_listenersAttached) {
      windowManager.removeListener(this);
      control.removeInvokeMethodListener(_invokeMethod);
      control.parent?.removeListener(_onPageChanged);
      _listenersAttached = false;
    }
    super.dispose();
  }

  /// Answers a request to quit the application on macOS.
  ///
  /// Cmd+Q, the application menu's Quit item and the Dock's Quit end the app
  /// through `NSApplication.terminate:`, which never asks the window whether
  /// it may close, so window_manager's prevent-close check does not see them.
  /// Flutter's app delegate turns the request into a cancelable
  /// `System.requestAppExit` that arrives here. While `prevent_close` is set
  /// and the window is not being destroyed, the quit is cancelled and reported
  /// as a `close` window event, the same event the window's close button
  /// sends, so the app can confirm and then call `destroy`.
  ///
  /// The quit goes ahead while no Python session can answer that event: the
  /// client is still connecting or reconnecting, or it shows the app's startup
  /// or crash error. `prevent_close` can still be set on the native window
  /// then, and cancelling would leave an app nobody can quit.
  ///
  /// It is registered on macOS only, and only for the top-level app: on
  /// Windows and Linux the engine's exit request comes from closing the window
  /// itself, which window_manager already intercepts, and an embedded app
  /// shares the host's native window, so its answer must not keep the host
  /// from quitting. It is registered in [init] rather than once the window
  /// state is loaded, so that [dispose] always removes it.
  Future<AppExitResponse> _onAppExitRequested() async {
    final backend = control.backend;
    if ((_preventClose ?? false) &&
        !_isClosing &&
        !backend.isLoading &&
        backend.error.isEmpty) {
      onWindowEvent("close");
      return AppExitResponse.cancel;
    }
    return AppExitResponse.exit;
  }

  @override
  void onWindowEvent(String eventName) {
    if (!isDesktopPlatform()) {
      return;
    }
    if (["resize", "resized", "move"].contains(eventName)) {
      return;
    }
    if (eventName == "close") {
      final preventClose = _preventClose ?? false;
      _isClosing = !preventClose;
      control.backend.onWindowEvent(
          eventName,
          _snapshotWindowState(focused: preventClose ? null : false));
      return;
    }
    if (eventName == "hide") {
      _visible = false;
      _focused = false;
      control.backend.onWindowEvent(
          eventName, _snapshotWindowState(visible: false, focused: false));
      return;
    }
    if (_isClosing) {
      control.backend.onWindowEvent(eventName, _snapshotWindowState());
      return;
    }

    () async {
      try {
        if (eventName == "show") {
          _visible = true;
          await _applyDeferredPlacementAfterShow();
        }

        final state = await getWindowState();
        _cacheWindowState(state);
        control.backend.onWindowEvent(eventName, state);
      } catch (e) {
        debugPrint("Error handling window event $eventName: $e");
      }
    }();
  }
}
