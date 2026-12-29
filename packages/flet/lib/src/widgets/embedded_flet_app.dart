import 'package:flutter/widgets.dart';

import '../flet_app.dart';
import '../flet_app_errors_handler.dart';
import '../flet_app_host.dart';
import '../flet_backend.dart';
import '../flet_extension.dart';
import '../host_requests.dart';
import '../transport/data_channel.dart';
import '../transport/flet_backend_channel.dart';
import '../utils/app_driver.dart';
import 'embedded_app_scope.dart';

/// Drives the app of an [EmbeddedFletApp] or of a `FletApp` control.
class EmbeddedFletAppController {
  // The run it drives: the latest one, when the app is run again.
  _EmbeddedFletAppViewState? _view;

  FletBackend? get _backend => _view?._backend;
  Element? get _app => _view?._appKey.currentContext as Element?;

  static const _notRunning = {
    "status": "error",
    "error": "The embedded app isn't running."
  };

  /// Waits until the app has rendered its UI and stayed quiet; see
  /// [FletBackend.waitIdle].
  Future<Map<String, dynamic>> waitIdle(
          {int idleMs = 300, int timeoutMs = 30000}) async =>
      await _backend?.waitIdle(idleMs: idleMs, timeoutMs: timeoutMs) ??
      _notRunning;

  /// Lists the controls on screen.
  Map<String, dynamic> describe({int maxItems = 100}) {
    final app = _app;
    if (app == null) {
      return {"status": "error", "error": "The embedded app isn't on screen."};
    }
    return {"status": "ok", ...AppDriver(app).describe(maxItems: maxItems)};
  }

  /// Runs [steps] (taps, typing, scrolling...) in the app, then waits for it
  /// to react.
  Future<Map<String, dynamic>> act(List<dynamic> steps,
      {String pointer = "touch",
      int idleMs = 500,
      int timeoutMs = 5000}) async {
    final app = _app;
    final backend = _backend;
    if (app == null || backend == null) return _notRunning;
    final result = await AppDriver(app).act(steps,
        pointer: pointer, targetTimeout: Duration(milliseconds: timeoutMs));
    // Then wait for the app to react: the handlers run in Python and
    // their UI updates arrive afterwards. A tap that changes nothing
    // counts as idle too.
    final idle = await backend.waitIdle(
        idleMs: idleMs, timeoutMs: timeoutMs, requireUpdate: false);
    return {
      "status": idle["status"],
      if (idle["error"] != null) "error": idle["error"],
      ...result,
    };
  }

  /// Answers the app's request [id]; see [FletBackend.completeHostRequest].
  bool completeHostRequest(int id, Map reply) =>
      _backend?.completeHostRequest(id, reply) ?? false;
}

/// Thrown by [EmbeddedFletApp.onRequest] to decline a request, such as when the
/// user said no. The app gets [message].
class HostRequestRefused implements Exception {
  final String message;

  const HostRequestRefused(this.message);

  @override
  String toString() => message;
}

/// A Flet app inside a Flutter app that isn't a Flet app itself.
///
/// Runs like the app of a `FletApp` control: in the box it is given, with its
/// own route, title and simulated window, which it reports here instead of
/// taking over the page. On web it can run in the browser's Python
/// ([forcePyodide]); the page must load Flet's `python.js`.
///
/// The app shares its host's storage, so [storagePrefix] and [isolated] have
/// no defaults: a prefix the host uses for nothing else, and whether the
/// app's Python is kept away from the host's page. The two are read once,
/// when the app starts; give the widget a new key to run it again.
class EmbeddedFletApp extends StatefulWidget {
  /// What the app connects to, or `null` for one that runs in the browser's
  /// Python from `args["app_package_url"]`.
  final String? url;
  final String assetsDir;
  final Map<String, dynamic>? args;
  final bool forcePyodide;
  final List<FletExtension> extensions;

  final String storagePrefix;
  final bool isolated;

  /// See [FletBackend.fileStorageQuota]; `null` means the default for an
  /// embedded app, [FletBackend.defaultEmbeddedFileStorageQuota].
  final int? fileStorageQuota;

  /// See [FletBackend.sharedPreferencesQuota]; `null` means the default for an
  /// embedded app, [FletBackend.defaultEmbeddedSharedPreferencesQuota].
  final int? sharedPreferencesQuota;

  final String bootScreenName;
  final Map<String, dynamic> bootScreenOptions;
  final String? appErrorMessage;
  final int? reconnectIntervalMs;
  final int? reconnectTimeoutMs;

  /// The route the host wants the app on, or `null` to leave it alone.
  final String? route;

  /// The window the app is told it has; see `EmbeddedAppScope.window`.
  final Map<String, dynamic>? windowState;

  /// The app's safe-area insets, instead of the host's.
  final EdgeInsets? mediaPadding;

  /// The light or dark mode of the device the app is shown as, instead of the
  /// host's.
  final Brightness? platformBrightness;

  final EmbeddedFletAppController? controller;
  final ValueChanged<String>? onError;
  final void Function(String text, bool isStderr)? onPythonOutput;
  final ValueChanged<String>? onRouteChanged;
  final ValueChanged<String>? onTitleChanged;
  final void Function(String name, Map<String, dynamic> args)? onWindowAction;

  /// Answers `page.request_host(name, args)`. The app gets an `unhandled`
  /// error when this throws an [UnsupportedError], for a request the host
  /// doesn't know, or when there's no handler; `refused` for a
  /// [HostRequestRefused], and `failed` for any other error.
  final Future<dynamic> Function(String name, dynamic args)? onRequest;

  const EmbeddedFletApp(
      {super.key,
      this.url,
      this.assetsDir = "",
      this.args,
      this.forcePyodide = false,
      this.extensions = const [],
      required this.storagePrefix,
      required this.isolated,
      this.fileStorageQuota,
      this.sharedPreferencesQuota,
      this.bootScreenName = "flet",
      this.bootScreenOptions = const {},
      this.appErrorMessage,
      this.reconnectIntervalMs,
      this.reconnectTimeoutMs,
      this.route,
      this.windowState,
      this.mediaPadding,
      this.platformBrightness,
      this.controller,
      this.onError,
      this.onPythonOutput,
      this.onRouteChanged,
      this.onTitleChanged,
      this.onWindowAction,
      this.onRequest})
      : assert(storagePrefix != "",
            "An embedded app needs a storage prefix of its own.");

  @override
  State<EmbeddedFletApp> createState() => _EmbeddedFletAppState();
}

class _EmbeddedFletAppState extends State<EmbeddedFletApp> {
  static int _nextId = 0;
  // Apps are told apart by address where they run (one worker each).
  final String _address = "embedded:host-${++_nextId}";
  final _ownController = EmbeddedFletAppController();
  late final _host = _WidgetAppHost(this);

  EmbeddedFletAppController get _controller =>
      widget.controller ?? _ownController;

  @override
  Widget build(BuildContext context) => EmbeddedFletAppView(
        controller: _controller,
        host: _host,
        url: widget.url ?? _address,
        assetsDir: widget.assetsDir,
        args: widget.args,
        forcePyodide: widget.forcePyodide,
        extensions: widget.extensions,
        storagePrefix: widget.storagePrefix,
        isolated: widget.isolated,
        fileStorageQuota: widget.fileStorageQuota,
        sharedPreferencesQuota: widget.sharedPreferencesQuota,
        bootScreenName: widget.bootScreenName,
        bootScreenOptions: widget.bootScreenOptions,
        appErrorMessage: widget.appErrorMessage,
        reconnectIntervalMs: widget.reconnectIntervalMs,
        reconnectTimeoutMs: widget.reconnectTimeoutMs,
        route: widget.route,
        windowState: widget.windowState,
        mediaPadding: widget.mediaPadding,
        platformBrightness: widget.platformBrightness,
        onRouteChanged: (route) => widget.onRouteChanged?.call(route),
        onTitleChanged: (title) => widget.onTitleChanged?.call(title),
        onWindowAction: (name, args) => widget.onWindowAction?.call(name, args),
      );
}

class _WidgetAppHost extends FletAppHost {
  final _EmbeddedFletAppState _state;

  const _WidgetAppHost(this._state);

  @override
  void onError(String message) {
    if (_state.mounted) _state.widget.onError?.call(message);
  }

  @override
  void onPythonOutput(String text, bool isStderr) {
    if (_state.mounted) _state.widget.onPythonOutput?.call(text, isStderr);
  }

  @override
  bool get handlesRequests => _state.mounted && _state.widget.onRequest != null;

  @override
  void onRequest(int id, String name, dynamic args) async {
    Map<String, dynamic> reply;
    try {
      reply = {"result": await _state.widget.onRequest!(name, args)};
    } on UnsupportedError catch (e) {
      reply = hostRequestError(
          "unhandled", e.message ?? "The host app doesn't handle '$name'.");
    } on HostRequestRefused catch (e) {
      reply = hostRequestError("refused", e.message);
    } catch (e) {
      reply = hostRequestError("failed", e.toString());
    }
    // Dropped if the app was closed or ran again meanwhile.
    _state._controller.completeHostRequest(id, reply);
  }
}

/// What a `FletApp` control and an [EmbeddedFletApp] have in common: the app
/// in the box it is given, with its own media, route, title and window.
class EmbeddedFletAppView extends StatefulWidget {
  final EmbeddedFletAppController controller;
  final int? controlId;
  final FletAppHost? host;
  final String url;
  final String assetsDir;
  final Map<String, dynamic>? args;
  final bool? forcePyodide;
  final List<FletExtension> extensions;
  final String storagePrefix;
  final bool isolated;
  final int? fileStorageQuota;
  final int? sharedPreferencesQuota;
  final String bootScreenName;
  final Map<String, dynamic> bootScreenOptions;
  final String? appErrorMessage;
  final int? reconnectIntervalMs;
  final int? reconnectTimeoutMs;
  final FletBackendChannelBuilder? channelBuilder;
  final DataChannelFactory? dataChannelFactory;
  final String? route;
  final Map<String, dynamic>? windowState;
  final EdgeInsets? mediaPadding;
  final Brightness? platformBrightness;
  final ValueChanged<String> onRouteChanged;
  final ValueChanged<String> onTitleChanged;
  final void Function(String name, Map<String, dynamic> args) onWindowAction;

  const EmbeddedFletAppView(
      {super.key,
      required this.controller,
      this.controlId,
      this.host,
      required this.url,
      required this.assetsDir,
      this.args,
      this.forcePyodide,
      required this.extensions,
      required this.storagePrefix,
      required this.isolated,
      this.fileStorageQuota,
      this.sharedPreferencesQuota,
      required this.bootScreenName,
      required this.bootScreenOptions,
      this.appErrorMessage,
      this.reconnectIntervalMs,
      this.reconnectTimeoutMs,
      this.channelBuilder,
      this.dataChannelFactory,
      this.route,
      this.windowState,
      this.mediaPadding,
      this.platformBrightness,
      required this.onRouteChanged,
      required this.onTitleChanged,
      required this.onWindowAction});

  @override
  State<EmbeddedFletAppView> createState() => _EmbeddedFletAppViewState();
}

class _EmbeddedFletAppViewState extends State<EmbeddedFletAppView> {
  final _errorsHandler = FletAppErrorsHandler();
  FletBackend? _backend;
  // The embedded app's element: its subtree is the app's UI and its box is
  // the app's page, so `describe`/`act` coordinates are the app's pixels.
  // One per run: shared by two runs, it would move the old app into the new
  // one instead of starting it.
  final _appKey = GlobalKey();

  @override
  void initState() {
    super.initState();
    widget.controller._view = this;
  }

  @override
  void didUpdateWidget(EmbeddedFletAppView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.controller != widget.controller) {
      _detach(oldWidget.controller);
      widget.controller._view = this;
    }
  }

  // A new run attaches before the old one is disposed.
  void _detach(EmbeddedFletAppController controller) {
    if (controller._view == this) controller._view = null;
  }

  @override
  void dispose() {
    _detach(widget.controller);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final app = FletApp(
      key: _appKey,
      controlId: widget.controlId,
      host: widget.host,
      reconnectIntervalMs: widget.reconnectIntervalMs,
      reconnectTimeoutMs: widget.reconnectTimeoutMs,
      bootScreenName: widget.bootScreenName,
      bootScreenOptions: widget.bootScreenOptions,
      appErrorMessage: widget.appErrorMessage,
      pageUrl: widget.url,
      assetsDir: widget.assetsDir,
      storagePrefix: widget.storagePrefix,
      isolated: widget.isolated,
      fileStorageQuota: widget.fileStorageQuota,
      sharedPreferencesQuota: widget.sharedPreferencesQuota,
      errorsHandler: _errorsHandler,
      extensions: widget.extensions,
      channelBuilder: widget.channelBuilder,
      dataChannelFactory: widget.dataChannelFactory,
      args: widget.args,
      forcePyodide: widget.forcePyodide,
      onBackendCreated: (backend) => _backend = backend,
    );

    return EmbeddedAppScope(
      route: widget.route,
      window: widget.windowState,
      onWindowAction: widget.onWindowAction,
      onRouteChanged: widget.onRouteChanged,
      onTitleChanged: widget.onTitleChanged,
      // Scope the embedded app's MediaQuery to *this widget's* box.
      //
      // Without this the guest inherits the host window's MediaQuery, so
      // `PageMedia` reports the host's size as the guest's `page.width`/`height`
      // and fires `on_resize` with it - a 393x852 phone preview believes it is
      // as big as the window around it. `size` also decides
      // `MediaQuery.orientation`, so portrait/landscape follows from it.
      child: LayoutBuilder(
        builder: (ctx, constraints) {
          var media = MediaQuery.of(ctx);
          // Unbounded constraints would make a nonsense size; leave the
          // inherited one alone in that case.
          if (constraints.biggest.isFinite) {
            media = media.copyWith(size: constraints.biggest);
          }
          // `mediaPadding`, when set, overrides what the guest sees as its
          // safe-area insets: `padding` is what SafeArea and
          // `page.media.padding` read, and `viewPadding` is the same thing
          // ignoring viewInsets, so the two are kept consistent.
          final padding = widget.mediaPadding;
          if (padding != null) {
            media = media.copyWith(padding: padding, viewPadding: padding);
          }
          // `platformBrightness`, when set, is the light/dark appearance of
          // the device the guest is previewed as. The guest's `PageMedia`
          // reads it from here into `page.platform_brightness`, and a
          // `SYSTEM` theme follows it.
          final brightness = widget.platformBrightness;
          if (brightness != null) {
            media = media.copyWith(platformBrightness: brightness);
          }
          return MediaQuery(data: media, child: app);
        },
      ),
    );
  }
}
