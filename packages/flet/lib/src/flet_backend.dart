import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:device_info_plus/device_info_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:msgpack_dart/msgpack_dart.dart' as msgpack;
import 'package:provider/provider.dart';

import 'flet_app_errors_handler.dart';
import 'flet_app_host.dart';
import 'flet_core_extension.dart';
import 'flet_extension.dart';
import 'host_requests.dart';
import 'models/asset_source.dart';
import 'models/boot_status.dart';
import 'models/control.dart';
import 'models/window_state.dart';
import 'protocol/control_event_body.dart';
import 'protocol/invoke_method_request_body.dart';
import 'protocol/invoke_method_response_body.dart';
import 'protocol/message.dart';
import 'protocol/page_media_data.dart';
import 'protocol/patch_control_request_body.dart';
import 'protocol/python_output_body.dart';
import 'protocol/register_client_request_body.dart';
import 'protocol/register_client_response_body.dart';
import 'protocol/session_crashed_body.dart';
import 'protocol/update_control_body.dart';
import 'testing/tester.dart';
import 'transport/data_channel.dart';
import 'transport/flet_backend_channel.dart';
import 'transport/flet_msgpack_decoder.dart';
import 'transport/flet_msgpack_encoder.dart';
import 'transport/protocol_muxed_data_channel.dart';
import 'utils/desktop.dart';
import 'utils/images.dart';
import 'utils/log_value.dart';
import 'utils/numbers.dart';
import 'utils/platform.dart';
import 'utils/platform_utils_web.dart'
    if (dart.library.io) "utils/platform_utils_non_web.dart";
import 'utils/session_store_web.dart'
    if (dart.library.io) "utils/session_store_non_web.dart";
import 'utils/uri.dart';
import 'utils/weak_value_map.dart';

/// FletBackend - Handles business logic, provides data, and acts as ChangeNotifier
/// A pending [FletBackend.waitIdle] call. Embedded backends only.
class _IdleWaiter {
  _IdleWaiter(this.idleMs);

  final int idleMs;
  final completer = Completer<Map<String, dynamic>>();
  Timer? quietTimer;
  Timer? timeoutTimer;
}

class FletBackend extends ChangeNotifier {
  static const String defaultAppErrorMessageTemplate =
      "The application encountered an error: {message}\n\n{details}";
  bool multiView = false;
  bool _disposed = false;
  final WeakReference<FletBackend>? _parentFletBackend;
  final Uri pageUri;
  final String assetsDir;
  final String bootScreenName;
  final Map<String, dynamic> bootScreenOptions;
  final String? appErrorMessage;
  final int? controlId;

  /// The app this one is shown in, or `null` for a top-level app.
  late final FletAppHost? _host;

  /// Prefix this app's [SharedPreferencesService] puts in front of every key,
  /// so apps that share one browser origin or device store don't see each
  /// other's keys.
  ///
  /// A top-level app takes it from `window.flet.storagePrefix` on web (empty
  /// elsewhere). An embedded app (a `FletApp` control) nests its own prefix
  /// under its host's: host `app.1.` + embedded `x.` gives `app.1.x.`, so an
  /// embedded app can never reach keys outside its host's space.
  final String storagePrefix;

  /// Whether to run this app's Pyodide worker with an opaque origin on web.
  /// A top-level app defaults to `window.flet.isolated`. Embedded apps can
  /// opt in, and every descendant of an isolated backend inherits isolation.
  /// Direct worker requests follow the browser's cross-site cookie rules.
  final bool isolated;

  /// Most bytes this app may keep in `ft.FileStorage`, or `null` for no limit.
  /// A top-level app has none; an embedded one gets
  /// [defaultEmbeddedFileStorageQuota] unless its host sets one.
  final int? fileStorageQuota;

  /// Most bytes this app may keep in `ft.SharedPreferences` (keys and values
  /// under its [storagePrefix]), or `null` for no limit. A top-level app has
  /// none; an embedded one gets [defaultEmbeddedSharedPreferencesQuota]
  /// unless its host sets one, so it can't fill the store its host shares
  /// (on web, the origin's `localStorage`, about 5 MB).
  final int? sharedPreferencesQuota;

  /// Quotas on ancestor prefixes whose usage includes this app's keys.
  final Map<String, int> ancestorPreferenceQuotas;

  static const defaultEmbeddedFileStorageQuota = 50 * 1024 * 1024;
  static const defaultEmbeddedSharedPreferencesQuota = 1024 * 1024;

  /// Notifies the boot screen of the current [BootStatus] (stage, any startup
  /// error, and whether boot is done). Kept in sync with [isLoading]/[error].
  ///
  /// May be injected by the embedder (e.g. a persistent boot overlay in the
  /// app bootstrap that needs the same notifier across both boot phases). When
  /// injected, this backend updates but does not own/dispose it.
  late final ValueNotifier<BootStatus> bootStatus;
  final bool _ownsBootStatus;
  final FletAppErrorsHandler? errorsHandler;
  late final List<FletExtension> extensions;
  final Map<String, dynamic>? args;
  final bool? forcePyodide;
  final Tester? tester;
  final Map<String, GlobalKey> globalKeys = {};

  /// The page's own navigator, set by the page while it is mounted. Services
  /// use it to show something over the app that isn't a control, such as
  /// WebAuth's prompt when the browser blocked its sign-in window.
  GlobalKey<NavigatorState>? pageNavigatorKey;

  final WeakValueMap<int, Control> controlsIndex = WeakValueMap<int, Control>();
  final int? _reconnectIntervalMs;
  final int? _reconnectTimeoutMs;
  int _reconnectStarted = 0;
  int _reconnectDelayMs = 0;
  int _connectionId = 0;
  bool _reconnectScheduled = false;
  FletBackendChannel? _backendChannel;
  final FletBackendChannelBuilder? _channelBuilder;
  late final DataChannelFactory _dataChannelFactory;
  final DataChannelFactory? _injectedDataChannelFactory;
  // Inbound mux registry for ProtocolMuxedDataChannel — type-byte 0x01
  // frames are routed by channel_id to the matching channel's deliver hook.
  // PythonBridge-backed DataChannels do NOT live in this registry (their
  // bytes arrive on their own native port, never on the Flet transport).
  final Map<int, ProtocolMuxedDataChannel> _dataChannels = {};
  final List<Message> _sendQueue = [];
  String route = "";
  bool isLoading = true;

  // At most one pending waitIdle() call. Null almost always: the patch path
  // then does a single null check and no timer, frame or message work.
  _IdleWaiter? _idleWaiter;
  final Completer<void> pageSizeUpdated = Completer<void>();
  String error = "";
  Size pageSize = Size.zero;
  Map<String, double> sizeBreakpoints = const {
    "xs": 0,
    "sm": 576,
    "md": 768,
    "lg": 992,
    "xl": 1200,
    "xxl": 1400
  };
  Brightness platformBrightness = Brightness.light;
  PageMediaData media = PageMediaData(
    padding: PaddingData(EdgeInsets.zero),
    viewPadding: PaddingData(EdgeInsets.zero),
    viewInsets: PaddingData(EdgeInsets.zero),
    devicePixelRatio: 0,
    orientation: Orientation.portrait,
    alwaysUse24HourFormat: false,
  );
  TargetPlatform platform = defaultTargetPlatform;

  late Control _page;

  FletBackend(
      {required this.pageUri,
      required this.assetsDir,
      required this.multiView,
      int? reconnectIntervalMs,
      int? reconnectTimeoutMs,
      this.errorsHandler,
      this.bootScreenName = "flet",
      this.bootScreenOptions = const {},
      this.appErrorMessage,
      this.controlId,
      this.args,
      this.forcePyodide,
      this.tester,
      required extensions,
      ValueNotifier<BootStatus>? bootStatus,
      FletBackendChannelBuilder? channelBuilder,
      DataChannelFactory? dataChannelFactory,
      String? storagePrefix,
      bool? isolated,
      int? fileStorageQuota,
      int? sharedPreferencesQuota,
      FletAppHost? host,
      FletBackend? parentFletBackend})
      : _parentFletBackend =
            parentFletBackend != null ? WeakReference(parentFletBackend) : null,
        isolated = parentFletBackend?.isolated == true ||
            (isolated ?? (parentFletBackend == null && getIsolatedPython())),
        storagePrefix = resolveStoragePrefix(
            storagePrefix: storagePrefix,
            parentPrefix: parentFletBackend?.storagePrefix,
            pageUri: pageUri),
        fileStorageQuota = _storageQuota(
            fileStorageQuota,
            defaultEmbeddedFileStorageQuota,
            host != null,
            parentFletBackend,
            storagePrefix,
            parentFletBackend?.fileStorageQuota),
        sharedPreferencesQuota = _storageQuota(
            sharedPreferencesQuota,
            defaultEmbeddedSharedPreferencesQuota,
            host != null,
            parentFletBackend,
            storagePrefix,
            parentFletBackend?.sharedPreferencesQuota),
        ancestorPreferenceQuotas = Map.unmodifiable({
          ...?parentFletBackend?.ancestorPreferenceQuotas,
          if (parentFletBackend?.sharedPreferencesQuota != null)
            parentFletBackend!.storagePrefix:
                parentFletBackend.sharedPreferencesQuota!,
        }),
        _reconnectTimeoutMs = reconnectTimeoutMs,
        _reconnectIntervalMs = reconnectIntervalMs,
        _channelBuilder = channelBuilder,
        _ownsBootStatus = bootStatus == null,
        _injectedDataChannelFactory = dataChannelFactory {
    _host = host ??
        (controlId != null && parentFletBackend != null
            ? _ParentAppHost(WeakReference(parentFletBackend), controlId!)
            : null);
    this.bootStatus = bootStatus ??
        ValueNotifier<BootStatus>(const BootStatus(BootStage.startingUp));
    _dataChannelFactory =
        _injectedDataChannelFactory ?? ProtocolMuxedDataChannelFactory(this);
    // add Flet extension with core controls and services
    this.extensions = [...extensions, FletCoreExtension()];

    // initial "empty" page
    _page = Control.fromMap({
      "_c": "Page",
      "_i": 1,
      "pwa": isProgressiveWebApp(),
      "web": kIsWeb,
      "debug": kDebugMode,
      "wasm": const bool.fromEnvironment('dart.tool.dart2wasm'),
      "test": tester != null || const bool.fromEnvironment("FLET_TEST"),
      "multi_view": multiView,
      "pyodide": isPyodideMode(),
      "window": {
        "_c": "Window",
        "_i": 2,
      }
    }, this);

    _page.addListener(_onPageUpdated);
    _onPageUpdated();

    final hostApp = _host;
    errorsHandler?.addListener(() {
      if (hostApp == null) {
        triggerControlEvent(page, "error", errorsHandler!.error!);
      } else {
        hostApp.onError(errorsHandler!.error!);
      }
    });
  }

  static int? _storageQuota(int? requested, int embeddedDefault, bool hosted,
      FletBackend? parent, String? prefix, int? parentLimit) {
    // An app embedded in a plain Flutter app has no parent backend, but shares
    // its host's storage all the same.
    if (parent == null) {
      return hosted ? requested ?? embeddedDefault : requested;
    }
    final limit = requested ?? embeddedDefault;
    return prefix == "" && parentLimit != null
        ? math.min(limit, parentLimit)
        : limit;
  }

  /// The [storagePrefix] for a backend.
  ///
  /// Top-level ([parentPrefix] is null): [storagePrefix] if given, else
  /// `window.flet.storagePrefix` on web, else empty.
  ///
  /// Embedded: [parentPrefix] followed by [storagePrefix], or by
  /// [defaultEmbeddedStoragePrefix] of [pageUri] when none was given - an
  /// embedded app is isolated from its host unless the host passes `""`.
  static String resolveStoragePrefix(
      {String? storagePrefix, String? parentPrefix, required Uri pageUri}) {
    if (parentPrefix == null) {
      return storagePrefix ?? getStoragePrefix();
    }
    return parentPrefix +
        (storagePrefix ?? defaultEmbeddedStoragePrefix(pageUri.toString()));
  }

  /// `fletapp.<8 hex digits>.`: a stable FNV-1a hash of [source] (the
  /// embedded app's URL), the same on every platform and every run.
  static String defaultEmbeddedStoragePrefix(String source) {
    var hash = 0x811c9dc5;
    for (final unit in source.codeUnits) {
      hash ^= unit;
      // hash * 0x01000193 split as (hash << 24) + hash * 0x193, so every
      // intermediate stays below 2^53 and web (JS numbers) matches native.
      hash = (((hash << 24) & 0xffffffff) + hash * 0x193) & 0xffffffff;
    }
    return "fletapp.${hash.toRadixString(16).padLeft(8, '0')}.";
  }

  static FletBackend of(BuildContext context) {
    return Provider.of<FletBackend>(context, listen: false);
  }

  Control get page => _page;

  void _onPageUpdated() {
    var newPlatform = parseTargetPlatform(
        _page.getString("platform"), defaultTargetPlatform)!;
    debugPrint("Page updated: $newPlatform $platform");
    if (newPlatform != platform) {
      platform = newPlatform;
      notifyListeners();
    }
  }

  bool get _isEmbedded => _host != null;

  /// Whether this app is shown inside another, with a `FletApp` control or an
  /// `EmbeddedFletApp`. An embedded app can't replace its host's page
  /// (`openWebBrowser`), and on web its `WebView` content runs in a sandboxed
  /// frame.
  bool get isEmbedded => _isEmbedded;

  late final HostRequests _hostRequests = HostRequests(
      send: (id, name, args) => _host?.onRequest(id, name, args));

  /// Asks the host app to do [name] with [args] (`page.request_host()`).
  ///
  /// The host answers with `FletApp.on_guest_request`, or the request fails
  /// at once when the app isn't embedded or its host has no handler. Returns
  /// the reply: see [HostRequests].
  Future<Map<String, dynamic>> requestHost(String name, dynamic args,
      {Duration? timeout}) {
    if (!_isEmbedded) {
      return Future.value(hostRequestError(
          "not_embedded", "The app isn't embedded in another app."));
    }
    if (!_host!.handlesRequests) {
      return Future.value(hostRequestError(
          "unhandled", "The host app doesn't handle requests."));
    }
    return _hostRequests.request(name, args, timeout: timeout);
  }

  /// Completes this embedded app's request [id] with its host's [reply]
  /// (`FletApp` `reply_guest_request`). Returns `false` if it isn't waiting.
  bool completeHostRequest(int id, Map reply) =>
      _hostRequests.complete(id, reply);

  /// Waits until this embedded app has rendered its UI and stayed quiet.
  ///
  /// Resolves `{"status": "idle"}` once at least one page update arrived and
  /// no further updates came for [idleMs] (after the next frame, so the UI is
  /// on screen); `{"status": "error", "error": ...}` when the app fails to
  /// start or crashes; `{"status": "timeout"}` after [timeoutMs] — e.g. an
  /// app that keeps updating continuously. A new call supersedes a pending
  /// one, which resolves with `timeout`.
  ///
  /// Only for embedded apps (a [FletApp] control inside another Flet app):
  /// it lets the host know when the embedded app is ready, e.g. before a
  /// screenshot. Costs nothing unless a call is pending.
  ///
  /// With [requireUpdate] `false`, the app also counts as idle when it sends
  /// no update at all for [idleMs], e.g. after a tap that changes nothing.
  Future<Map<String, dynamic>> waitIdle(
      {int idleMs = 300, int timeoutMs = 30000, bool requireUpdate = true}) {
    if (!_isEmbedded) {
      return Future.value({
        "status": "error",
        "error": "wait_idle is only available for embedded apps."
      });
    }
    final previous = _idleWaiter;
    if (previous != null) {
      _completeIdle(previous, "timeout");
    }
    final waiter = _IdleWaiter(idleMs);
    _idleWaiter = waiter;
    waiter.timeoutTimer = Timer(Duration(milliseconds: timeoutMs),
        () => _completeIdle(waiter, "timeout"));
    if (!isLoading && error.isNotEmpty) {
      _completeIdle(waiter, "error", error);
    } else if (!requireUpdate) {
      _restartIdleTimer(waiter);
    }
    return waiter.completer.future;
  }

  void _restartIdleTimer(_IdleWaiter waiter) {
    waiter.quietTimer?.cancel();
    waiter.quietTimer = Timer(Duration(milliseconds: waiter.idleMs), () {
      if (_idleWaiter != waiter) {
        return;
      }
      // Complete after the next frame, so the last update is on screen.
      WidgetsBinding.instance
          .addPostFrameCallback((_) => _completeIdle(waiter, "idle"));
      WidgetsBinding.instance.scheduleFrame();
    });
  }

  void _completeIdle(_IdleWaiter waiter, String status, [String? message]) {
    waiter.quietTimer?.cancel();
    waiter.timeoutTimer?.cancel();
    if (_idleWaiter == waiter) {
      _idleWaiter = null;
    }
    if (!waiter.completer.isCompleted) {
      waiter.completer.complete({"status": status, "error": message});
    }
  }

  void _failIdle(String message) {
    final waiter = _idleWaiter;
    if (waiter != null) {
      _completeIdle(waiter, "error", message);
    }
  }

  @override
  void dispose() {
    debugPrint("Disposing Flet backend.");
    _failIdle("The embedded app was closed.");
    _hostRequests.cancelAll("unhandled", "The app was closed.");
    _disposed = true;
    _page.removeListener(_onPageUpdated);
    _page.dispose();
    _backendChannel?.disconnect();
    if (_ownsBootStatus) {
      bootStatus.dispose();
    }
    super.dispose();
  }

  Future<void> connect() async {
    debugPrint("Connecting to Flet backend $pageUri...");
    // A newer connection attempt makes every earlier channel stale: only the
    // channel of the latest attempt may trigger a reconnect.
    final connectionId = ++_connectionId;
    _reconnectScheduled = false;
    void onChannelDisconnect() {
      if (connectionId == _connectionId) _onDisconnect();
    }

    try {
      final builder = _channelBuilder;
      if (builder != null) {
        // Embedder-supplied transport (e.g. serious_python's in-process FFI
        // bridge). The builder is responsible for the entire transport
        // lifecycle; we just wire its callbacks to ours.
        _backendChannel =
            builder(onDisconnect: onChannelDisconnect, onPacket: _onPacket);
      } else {
        _backendChannel = FletBackendChannel(
            address: pageUri.toString(),
            args: args ?? {},
            forcePyodide: forcePyodide == true,
            isolated: isolated,
            // Only a trusted parent can designate an archive for the page to fetch.
            allowAppPackageProxy: _parentFletBackend == null ||
                _parentFletBackend?.target?.isolated == false,
            storagePrefix: storagePrefix,
            embedded: _isEmbedded,
            onDisconnect: onChannelDisconnect,
            onPacket: _onPacket);
      }
      await _backendChannel!.connect();
      if (_disposed || connectionId != _connectionId) return;
      _registerClient();
    } on FletAppStartupException catch (e) {
      if (_disposed || connectionId != _connectionId) return;
      debugPrint("Flet app failed to start: $e");
      isLoading = false;
      error = e.toString();
      notifyListeners();
      errorsHandler?.onError(error);
      _failIdle(error);
    } catch (e) {
      if (_disposed || connectionId != _connectionId) return;
      debugPrint("Error connecting to Flet backend: $e");
      error = e.toString();
      _onDisconnect();
    }
  }

  /// Opens a dedicated [DataChannel] for high-throughput byte traffic from a
  /// widget. In embedded mode this is backed by a fresh `PythonBridge`; in
  /// dev / web modes it is a logical channel multiplexed over the active
  /// [FletBackendChannel] (see [ProtocolMuxedDataChannelFactory]).
  ///
  /// Must be called from the main Isolate (it doesn't escape there, but
  /// the returned channel is main-Isolate-bound either way).
  DataChannel openDataChannel() => _dataChannelFactory.open();

  // ---------------------------------------------------------------------
  // Mux registry — used by ProtocolMuxedDataChannel only.
  // ---------------------------------------------------------------------

  /// Registers a muxed data channel so inbound 0x01 frames for [id] are
  /// routed to it. Called from [ProtocolMuxedDataChannel.<ctor>].
  void registerDataChannel(int id, ProtocolMuxedDataChannel channel) {
    assert(!_dataChannels.containsKey(id), "duplicate data channel id $id");
    _dataChannels[id] = channel;
  }

  /// Removes [id] from the routing table. Called from
  /// [ProtocolMuxedDataChannel.close]. Idempotent — frames for an
  /// unregistered id are silently dropped.
  void unregisterDataChannel(int id) {
    _dataChannels.remove(id);
  }

  /// Sends a fully-formed packet on the active transport. Used by
  /// [ProtocolMuxedDataChannel] to ship `[0x01][channel_id:u32 LE][bytes]`
  /// alongside regular protocol traffic.
  void sendRawPacket(Uint8List packet) {
    _backendChannel?.send(packet);
  }

  _registerClient() {
    _send(
        Message(
            action: MessageAction.registerClient,
            payload: RegisterClientRequestBody(
                sessionId: SessionStore.getSessionId(),
                pageName: getWebPageName(pageUri),
                page: {
                  "route": page.get("route"),
                  "pwa": page.get("pwa"),
                  "web": page.get("web"),
                  "debug": page.get("debug"),
                  "wasm": page.get("wasm"),
                  "test": page.get("test"),
                  "multi_view": page.get("multi_view"),
                  "pyodide": page.get("pyodide"),
                  "platform_brightness": page.get("platform_brightness"),
                  "width": page.get("width"),
                  "height": page.get("height"),
                  "platform": page.get("platform"),
                  // Explicit key list: a value set on the Dart page control
                  // reaches Python only if it is named here.
                  "embedded": _isEmbedded,
                  "window": page.child("window", visibleOnly: false)!.toMap(),
                  "media": page.get("media"),
                }).toMap()),
        unbuffered: true);
  }

  _onClientRegistered(RegisterClientResponseBody resp) {
    if (resp.error?.isEmpty ?? true) {
      // all good!
      // if a root FletApp, store session ID globally
      if (!_isEmbedded) {
        SessionStore.setSessionId(resp.sessionId);
      }
      isLoading = false;
      _reconnectDelayMs = 0;
      error = "";

      page.update(resp.patch, shouldNotify: true);

      // drain send queue
      debugPrint("Send queue: ${_sendQueue.length}");
      for (var message in _sendQueue) {
        _send(message);
      }
      _sendQueue.clear();
    } else {
      // error response!
      isLoading = false;
      error = resp.error!;
      _reconnectDelayMs = 0;
    }
    _reconnectDelayMs = 0;
    notifyListeners();
  }

  void onRouteUpdated(String newRoute) {
    debugPrint("Route changed: $newRoute");

    if (route == "" && isLoading) {
      () async {
        await pageSizeUpdated.future;
        debugPrint("Registering web client with route: $newRoute");
        String platform = defaultTargetPlatform.name.toLowerCase();
        if (platform == "android" && !kIsWeb) {
          try {
            DeviceInfoPlugin deviceInfo = DeviceInfoPlugin();
            AndroidDeviceInfo androidInfo = await deviceInfo.androidInfo;
            if (androidInfo.systemFeatures
                .contains('android.software.leanback')) {
              platform = "android_tv";
            }
          } on Exception catch (e) {
            debugPrint(e.toString());
          }
        }

        // update page details
        // `embedded` lets the app's own code know it is running as a guest
        // inside another Flet app, so it can skip things the host owns -
        // window management above all. The framework keys off it too.
        page.update({
          "route": newRoute,
          "platform": platform,
          "embedded": _isEmbedded
        }, shouldNotify: false);

        // connect to the server
        connect();
      }();
    } else {
      // existing route change
      debugPrint("New page route: $newRoute");
      _sendRouteChangeEvent(newRoute);
    }

    route = newRoute;
    notifyListeners();
  }

  /// Triggers a control event for the specified [control].
  ///
  /// This method checks if the control has an event handler for the given
  /// [eventName] and triggers the event if the application is not in a loading state.
  ///
  /// - [control]: The control for which the event is triggered.
  /// - [eventName]: The name of the event to trigger.
  /// - [eventData]: Optional data to pass along with the event.
  void triggerControlEvent(Control control, String eventName,
      [dynamic eventData]) {
    if (control.get("on_$eventName") == true) {
      debugLog(() =>
          "${control.type}(${control.id}).on_$eventName(${logValue(eventData)})");
      triggerControlEventById(control.id, eventName, eventData);
    }
  }

  void triggerControlEventById(int controlId, String eventName,
      [dynamic eventData]) {
    _send(Message(
        action: MessageAction.controlEvent,
        payload: ControlEventBody(
                target: controlId, name: eventName, data: eventData)
            .toMap()));
  }

  void _sendRouteChangeEvent(String route) {
    updateControl(page.id, {"route": route}, notify: true);
    triggerControlEventById(page.id, "route_change", {"route": route});
  }

  void onWindowEvent(String eventName, WindowState windowState) {
    debugPrint("Window event - $eventName: $windowState");
    var window = page.get("window");
    if (window != null && window is Control) {
      updateControl(window.id, windowState.toMap());
      triggerControlEvent(window, "event", {"type": eventName});
      notifyListeners();
    }
  }

  void updatePageSize(Size newSize, {Control? view}) async {
    debugPrint("Page size updated: $newSize");
    pageSize = newSize;
    var newProps = {"width": newSize.width, "height": newSize.height};
    var ctrl = view ?? page;
    updateControl(ctrl.id, newProps);

    // Initial page sizing should only hydrate Python state. Later size changes
    // must reach Python even if no explicit "on_resize" handler is set.
    if (pageSizeUpdated.isCompleted) {
      triggerControlEventById(ctrl.id, "resize", newProps);
    }

    // Only a root app owns the OS window. For an embedded app
    // this would read the *host's* real window and stamp it over the window
    // state the host is simulating - reporting the host's geometry as the
    // guest's, undoing maximize/restore on the next resize, and firing a
    // `resized` event for a window the app is not in. Its window is driven by
    // EmbeddedWindowService instead.
    if (isDesktopPlatform() && !_isEmbedded) {
      var windowState = await getWindowState();
      if (_disposed) return;
      debugPrint("Window state updated: $windowState");
      var window = page.child("window", visibleOnly: false)!;
      updateControl(window.id, windowState.toMap());
      triggerControlEvent(window, "event", {"type": "resized"});
    }

    if (!pageSizeUpdated.isCompleted) {
      pageSizeUpdated.complete();
    }
    notifyListeners();
  }

  void updateBrightness(Brightness newBrightness) {
    debugPrint("Platform brightness updated: $newBrightness");
    platformBrightness = newBrightness;
    updateControl(page.id, {"platform_brightness": newBrightness.name});
    triggerControlEventById(
        page.id, "platform_brightness_change", newBrightness.name);
    notifyListeners();
  }

  void updateMedia(PageMediaData newMedia, {Control? view}) {
    debugPrint("Page media updated: $newMedia");
    media = newMedia;
    var ctrl = view ?? page;
    updateControl(ctrl.id, {"media": newMedia.toMap()});
    // Initial page media should only hydrate Python state. Later media changes
    // must reach Python even if no explicit "on_media_change" handler is set.
    if (pageSizeUpdated.isCompleted) {
      triggerControlEventById(ctrl.id, "media_change", newMedia.toMap());
    }
    notifyListeners();
  }

  /// Updates the properties of a control with the given [id].
  ///
  /// This method takes a control's unique identifier [id] and a map of
  /// properties [props] to update the control's state. The [props] map
  /// contains key-value pairs where the key is the property name and the
  /// value is the new value for that property.
  ///
  /// - [id]: The unique identifier of the control to be updated.
  /// - [props]: A map of property names and their corresponding new values.
  /// - [dart]: A boolean indicating whether to apply the patch in Dart. Defaults to `true`.
  /// - [python]: A boolean indicating whether to send the update to the Python backend. Defaults to `true`.
  /// - [notify]: A boolean indicating whether to notify listeners after applying the patch. Defaults to `false`.
  ///
  /// This method is typically used to modify the state of a control dynamically.
  void updateControl(int id, Map<String, dynamic> props,
      {bool dart = true, bool python = true, bool notify = false}) {
    var control = controlsIndex.get(id);
    if (control != null) {
      if (dart) {
        control.update(props, shouldNotify: notify);
      }
      if (python) {
        _send(Message(
            action: MessageAction.updateControl,
            payload: UpdateControlBody(id: id, props: props).toMap()));
      }
    }
  }

  /// Retrieves the asset source for a given [src].
  ///
  /// This method determines the source of an asset based on the provided [src],
  /// the current page URI, and the assets directory. It returns an [AssetSource]
  /// object that represents the resolved asset source.
  ///
  /// - [src]: The relative or absolute path to the asset.
  /// - Returns: An [AssetSource] object representing the resolved asset source.
  AssetSource getAssetSource(String src) {
    return getAssetSrc(src, pageUri, assetsDir);
  }

  /// Inbound transport dispatcher. Every packet starts with a 1-byte type
  /// discriminator:
  ///   0x00 → MsgPack-encoded Flet control frame (the existing protocol).
  ///   0x01 → raw DataChannel frame `[channel_id:u32 LE][payload]`.
  void _onPacket(Uint8List packet) {
    if (packet.isEmpty) {
      debugPrint("Dropping empty packet");
      return;
    }
    final type = packet[0];
    if (type == 0x00) {
      // Decode the MsgPack body and dispatch as a Flet protocol message.
      final body = msgpack.deserialize(Uint8List.sublistView(packet, 1),
          extDecoder: FletMsgpackDecoder());
      _onMessage(Message.fromList(body));
    } else if (type == 0x01) {
      if (packet.length < 5) {
        debugPrint(
            "Dropping malformed data channel frame (len=${packet.length})");
        return;
      }
      final channelId =
          ByteData.sublistView(packet, 1, 5).getUint32(0, Endian.little);
      final channel = _dataChannels[channelId];
      if (channel == null) {
        // Stale frame after channel.close() — silently drop.
        return;
      }
      channel.deliver(Uint8List.sublistView(packet, 5));
    } else {
      debugPrint(
          "Dropping packet with unknown type byte 0x${type.toRadixString(16)}");
    }
  }

  void _onMessage(Message message) {
    debugLog(() => "Received message: ${logValue(message.toList())}");
    switch (message.action) {
      case MessageAction.registerClient:
        _onClientRegistered(
            RegisterClientResponseBody.fromJson(message.payload));
        break;
      case MessageAction.sessionCrashed:
        _onSessionCrashed(SessionCrashedBody.fromJson(message.payload));
        break;
      case MessageAction.patchControl:
        _onPatchControl(PatchControlRequestBody.fromJson(message.payload));
        break;
      case MessageAction.invokeControlMethod:
        _onInvokeMethod(InvokeMethodRequestBody.fromJson(message.payload));
        break;
      case MessageAction.pythonOutput:
        _onPythonOutput(PythonOutputBody.fromJson(message.payload));
        break;
      default:
    }
  }

  void _onPythonOutput(PythonOutputBody body) {
    // Nested FletApp: bubble the line to the outer backend so the
    // host page can render it (same shape as errorsHandler bubbling
    // at lines 135-148). Root FletApp: nothing to bubble to, so fall
    // back to the browser console — preserves Pyodide's default
    // visibility now that we've taken over its stdout/stderr hooks.
    final host = _host;
    if (host != null) {
      host.onPythonOutput(body.text, body.isStderr);
    } else {
      // Use `print` rather than `debugPrint` — main.dart silences
      // debugPrint in release builds, which would swallow this fallback.
      final line = body.text.endsWith('\n')
          ? body.text.substring(0, body.text.length - 1)
          : body.text;
      if (body.isStderr) {
        // ignore: avoid_print
        print("[stderr] $line");
      } else {
        // ignore: avoid_print
        print(line);
      }
    }
  }

  _onPatchControl(PatchControlRequestBody req) {
    var control = controlsIndex.get(req.id);
    final idleWaiter = _idleWaiter;
    if (idleWaiter != null) {
      _restartIdleTimer(idleWaiter);
    }
    if (control != null) {
      control.applyPatch(req.patch, this);
      //debugPrint("patched control: $control");
      //debugPrint("_controlsIndex.length: ${_controlsIndex.length}");
    } else {
      // The server sent an update for a control this client cannot resolve, so
      // the two have diverged and this screen is now silently stale. Report it
      // rather than dropping it: from the user's side the app simply stops
      // responding, with nothing logged anywhere to explain why.
      //
      // Use `print` rather than `debugPrint` - main.dart nulls debugPrint in
      // release builds, which is exactly where this needs to be visible.
      //
      // ignore: avoid_print
      print("Flet: dropped a patch for unknown control ${req.id} - "
          "the client is out of sync with the server and needs a reload.");
    }
  }

  _onInvokeMethod(InvokeMethodRequestBody req) async {
    var control = controlsIndex.get(req.controlId);
    dynamic result;
    String? error;
    if (control != null) {
      try {
        result = await control.invokeMethod(req.name, req.args, req.timeout);
      } catch (e) {
        error = e.toString();
      }
    } else {
      error =
          "Calling ${req.name} method of inexistent control: ${req.controlId}";
    }

    // The guest session resolves connection-bound calls when it disconnects.
    if (_disposed) return;
    _send(Message(
        action: MessageAction.invokeControlMethod,
        payload: InvokeMethodResponseBody(
                controlId: req.controlId,
                callId: req.callId,
                result: result,
                error: error)
            .toMap()));
  }

  _onSessionCrashed(SessionCrashedBody body) {
    error = body.message;
    notifyListeners();
    if (_isEmbedded) {
      // Let the host know too (FletApp.on_error): an exception in the
      // embedded app's main() or an event handler otherwise only shows in
      // the embedded app's own error screen.
      errorsHandler?.onError(body.message);
      _failIdle(body.message);
    }
  }

  @override
  void notifyListeners() {
    // Keep the boot screen status in sync with the loading/error state.
    // While loading (incl. reconnecting) show the loading state; show the
    // error only once loading has settled with an error present.
    final err =
        (!isLoading && error.isNotEmpty) ? formatAppErrorMessage(error) : null;
    final newStatus = BootStatus(BootStage.startingUp,
        error: err, done: !isLoading && error.isEmpty);
    if (bootStatus.value != newStatus) {
      bootStatus.value = newStatus;
    }
    super.notifyListeners();
  }

  String formatAppErrorMessage(String rawError) {
    if (rawError.isEmpty) {
      return "";
    }
    var template = appErrorMessage ?? defaultAppErrorMessageTemplate;
    final lines = const LineSplitter().convert(rawError);
    final message = lines.isNotEmpty ? lines.first : "";
    final details = lines.length > 1 ? lines.sublist(1).join("\n") : "";
    template = template.replaceAll("{message}", message);
    if (details.isEmpty) {
      template = template.replaceAll(RegExp(r'(\r?\n)*\{details\}'), "");
    } else {
      template = template.replaceAll("{details}", details);
    }
    return template.trimRight();
  }

  _reconnect(int reconnectDelayMs) {
    isLoading = true;
    _reconnectDelayMs = reconnectDelayMs;
    notifyListeners();
  }

  _onDisconnect() {
    // One reconnect at a time: a second disconnect report for the same
    // connection must not start a second, competing reconnect chain.
    if (_disposed || _reconnectScheduled) {
      return;
    }

    _hostRequests.cancelAll("unhandled", "The app was disconnected.");
    var nextReconnectDelayMs = _reconnectDelayMs;
    if (nextReconnectDelayMs == 0) {
      _reconnectStarted = DateTime.now().millisecondsSinceEpoch;
    }

    // set/update timeout
    nextReconnectDelayMs = nextReconnectDelayMs == 0 ||
            _backendChannel!.isLocalConnection
        ? _reconnectIntervalMs ?? _backendChannel!.defaultReconnectIntervalMs
        : nextReconnectDelayMs * 2;

    if (_reconnectTimeoutMs == null ||
        (DateTime.now().millisecondsSinceEpoch - _reconnectStarted) <
            _reconnectTimeoutMs!) {
      // re-connect, keeping any error we captured: the boot screen hides it
      // while loading, but it is what we report if the retries run out.
      _reconnect(nextReconnectDelayMs);

      debugPrint("Reconnect in $nextReconnectDelayMs milliseconds");
      _reconnectScheduled = true;
      Future.delayed(Duration(milliseconds: nextReconnectDelayMs))
          .then((value) async {
        await connect();
      });
    } else {
      final message = error != ""
          ? error
          : "Error connecting to a Flet service in a timely manner.";
      errorsHandler?.onError(message);
      _failIdle(message);
    }
  }

  _send(Message message, {bool unbuffered = false}) {
    if (unbuffered || !isLoading) {
      debugLog(() => "_send: ${message.action} ${logValue(message.payload)}");
      final encoded =
          msgpack.serialize(message.toList(), extEncoder: FletMsgpackEncoder());
      final packet = Uint8List(1 + encoded.length);
      packet[0] = 0x00;
      packet.setRange(1, packet.length, encoded);
      _backendChannel?.send(packet);
    } else {
      _sendQueue.add(message);
    }
  }
}

/// The host of a `FletApp` control's app: the control's own backend, which
/// sends what happens in the app to its Python as the control's events.
class _ParentAppHost extends FletAppHost {
  final WeakReference<FletBackend> _parent;
  final int _controlId;

  const _ParentAppHost(this._parent, this._controlId);

  void _trigger(String name, dynamic data) =>
      _parent.target?.triggerControlEventById(_controlId, name, data);

  @override
  void onError(String message) => _trigger("error", message);

  @override
  void onPythonOutput(String text, bool isStderr) =>
      _trigger("python_output", {"text": text, "is_stderr": isStderr});

  @override
  bool get handlesRequests {
    final parent = _parent.target;
    return parent != null &&
        !parent._disposed &&
        (parent.controlsIndex
                .get(_controlId)
                ?.hasEventHandler("guest_request") ??
            false);
  }

  @override
  void onRequest(int id, String name, dynamic args) => _trigger(
      "guest_request", {"request_id": id, "request": name, "args": args});
}
