import 'package:flutter/widgets.dart';

import '../embedded_dart_bridge.dart';
import '../flet_backend.dart';
import '../models/control.dart';
import '../utils/edge_insets.dart';
import '../utils/numbers.dart';
import '../utils/theme.dart';
import '../widgets/embedded_flet_app.dart';
import 'base_controls.dart';

class FletAppControl extends StatefulWidget {
  final Control control;

  FletAppControl({Key? key, required this.control})
      : super(key: key ?? ValueKey("control_${control.id}"));

  @override
  State<FletAppControl> createState() => _FletAppControlState();
}

class _FletAppControlState extends State<FletAppControl> {
  EmbeddedDartBridge? _dartBridge;
  final _controller = EmbeddedFletAppController();

  @override
  void initState() {
    super.initState();
    widget.control.addInvokeMethodListener(_invokeMethod);
    // When this embedded app is addressed as `dartbridge://`, run it over an
    // in-process dart_bridge channel instead of a socket. The native port is
    // Dart-allocated, so we allocate it here and hand it to the host's Python
    // via a `connect` control event — the host then serves that port with a
    // FletDartBridgeServer. The embedded backend's send-retry loop covers the
    // window until the server registers. Falls back to the URL transport when
    // dart_bridge isn't available (web / desktop dev): _dartBridge stays null.
    final url = widget.control.getString("url", "")!;
    if (url.startsWith("dartbridge://") && embeddedDartBridgeConnector != null) {
      final bridge = embeddedDartBridgeConnector!();
      _dartBridge = bridge;
      widget.control.triggerEvent("connect", bridge.port);
    }
  }

  @override
  void dispose() {
    widget.control.removeInvokeMethodListener(_invokeMethod);
    _dartBridge?.dispose();
    super.dispose();
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "wait_idle":
        return _controller.waitIdle(
            idleMs: parseInt(args["idle_ms"], 300)!,
            timeoutMs: parseInt(args["timeout_ms"], 30000)!);
      case "reply_guest_request":
        // A reply to a request of an earlier run of the embedded app, or to
        // one that timed out, is dropped.
        _controller.completeHostRequest(
            parseInt(args["request_id"], 0)!, Map.from(args));
        return null;
      case "describe":
        return _controller.describe(maxItems: parseInt(args["max_items"], 100)!);
      case "act":
        return _controller.act(args["steps"] is List ? args["steps"] : const [],
            pointer: args["pointer"] == "mouse" ? "mouse" : "touch",
            idleMs: parseInt(args["idle_ms"], 500)!,
            timeoutMs: parseInt(args["timeout_ms"], 5000)!);
      default:
        throw Exception("Unknown FletApp method: $name");
    }
  }

  @override
  Widget build(BuildContext context) {
    debugPrint("FletApp build: ${widget.control.id}");

    var url = widget.control.getString("url", "")!;
    var assetsDir = widget.control.getString("assets_dir", "")!;
    // `null` (not set) isolates the embedded app from its host under a prefix
    // derived from what it runs - its URL, else its assets location - which is
    // stable across reloads, unlike the synthesized address below. `""` shares
    // the host's keys. FletBackend nests either under the host's own prefix.
    var storagePrefix = widget.control.getString("storage_prefix") ??
        FletBackend.defaultEmbeddedStoragePrefix(
            url.isNotEmpty ? url : (assetsDir.isNotEmpty ? assetsDir : "embedded"));
    // Multiple embedded FletApps on the same page (e.g. a Preview inside
    // another Flet app) each leave `url` empty, which collides in the
    // JS-side worker registry keyed on `address`. Synthesize a unique
    // address from the control id so each backend channel is its own.
    if (url.isEmpty) {
      url = "embedded:${widget.control.id}";
    }
    var reconnectIntervalMs = widget.control.getInt("reconnect_interval_ms");
    var reconnectTimeoutMs = widget.control.getInt("reconnect_timeout_ms");
    var bootScreenName = widget.control.getString("boot_screen_name", "flet")!;
    var rawBootScreenOptions = widget.control.get("boot_screen_options");
    var bootScreenOptions = rawBootScreenOptions is Map
        ? Map<String, dynamic>.from(rawBootScreenOptions)
        : <String, dynamic>{};
    var appErrorMessage = widget.control.getString("app_error_message");

    return LayoutControl(
      control: widget.control,
      child: EmbeddedFletAppView(
        controller: _controller,
        controlId: widget.control.id,
        reconnectIntervalMs: reconnectIntervalMs,
        reconnectTimeoutMs: reconnectTimeoutMs,
        bootScreenName: bootScreenName,
        bootScreenOptions: bootScreenOptions,
        appErrorMessage: appErrorMessage,
        url: url,
        assetsDir: assetsDir,
        storagePrefix: storagePrefix,
        isolated: widget.control.getBool("isolated", false)!,
        fileStorageQuota: widget.control.getInt("file_storage_quota"),
        sharedPreferencesQuota:
            widget.control.getInt("shared_preferences_quota"),
        extensions: FletBackend.of(context).extensions,
        // In-process dart_bridge transport for `dartbridge://` embedded apps;
        // null otherwise, so FletApp uses its URL-scheme channel factory.
        channelBuilder: _dartBridge?.channelBuilder,
        dataChannelFactory: _dartBridge?.dataChannelFactory,
        args: widget.control.get("args") != null
            ? Map<String, dynamic>.from(widget.control.get("args"))
            : null,
        forcePyodide: widget.control.getBool("force_pyodide"),
        mediaPadding: widget.control.getPadding("media_padding"),
        platformBrightness:
            parseBrightness(widget.control.getString("platform_brightness")),
        route: widget.control.getString("route"),
        windowState: widget.control.get("window_state") is Map
            ? Map<String, dynamic>.from(widget.control.get("window_state"))
            : null,
        onWindowAction: (name, args) => widget.control
            .triggerEvent("window_event", {"action": name, "data": args}),
        onRouteChanged: (r) {
          // Guarded so the write-back does not bounce straight back down as a
          // push; EmbeddedAppScope compares routes on the way in too.
          if (r == widget.control.getString("route")) return;
          widget.control.updateProperties({"route": r});
          widget.control.triggerEvent("route_change", r);
        },
        onTitleChanged: (t) {
          if (t == widget.control.getString("title")) return;
          widget.control.updateProperties({"title": t});
          widget.control.triggerEvent("title_change", t);
        },
      ),
    );
  }
}
