import 'dart:js_interop';

import 'package:flutter/foundation.dart';

import 'flet_backend_channel.dart';

@JS()
external JSPromise jsConnect(String appId, JSAny args,
    JSExportedDartFunction onMessage, JSAny options);

/// Transfers `data`'s JavaScript buffer to the Python worker without copying it
/// across the worker boundary. Callers must not access the packet after sending:
/// JavaScript builds share its buffer with `data`, which becomes detached.
/// Wasm builds copy Dart-allocated packets once when converting them to JS.
@JS()
external void jsSend(String appId, JSUint8Array data);

@JS()
external void jsDisconnect(String appId);

/// Marks the worker's "your script never started a UI" report, so a host page
/// embedding the app can render something friendlier than a crash panel.
/// It is addressed to that host, not to the person looking at the page, so it
/// is stripped before the message reaches the boot screen.
const _noUiSentinel = "__flet_no_ui__:";

/// Returns [error] with a leading [_noUiSentinel] marker removed, or unchanged
/// if it carries none.
///
/// Searches rather than matching a prefix: the worker's string reaches us
/// through a rejected JS promise, so the marker is not guaranteed to survive at
/// offset 0.
String _stripNoUiSentinel(String error) {
  final start = error.indexOf(_noUiSentinel);
  return start == -1
      ? error
      : error.substring(start + _noUiSentinel.length).trimLeft();
}

class FletJavaScriptBackendChannel implements FletBackendChannel {
  final String address;
  final Map<String, dynamic> args;

  /// Run the Python worker isolated from the page; see
  /// [FletBackend.isolated].
  final bool isolated;
  final bool allowAppPackageProxy;

  /// The app's [FletBackend.storagePrefix], which its Python reads from
  /// `FLET_APP_STORAGE_PREFIX`.
  final String storagePrefix;
  final FletBackendChannelOnPacketCallback onPacket;
  final FletBackendChannelOnDisconnectCallback onDisconnect;

  FletJavaScriptBackendChannel(
      {required this.address,
      required this.args,
      this.isolated = false,
      this.allowAppPackageProxy = false,
      this.storagePrefix = "",
      required this.onDisconnect,
      required this.onPacket});

  @override
  connect() async {
    debugPrint("Connecting to Flet JavaScript channel $address...");
    try {
      await jsConnect(address, args.jsify()!, _onMessage.toJS,
              {
                "isolated": isolated,
                "allowAppPackageProxy": allowAppPackageProxy,
                "storagePrefix": storagePrefix,
              }.jsify()!)
          .toDart;
    } catch (e) {
      // Worker startup errors (including cancellation) are final for this
      // connection. There is no remote server to reconnect to.
      throw FletAppStartupException(_stripNoUiSentinel(e.toString()));
    }
  }

  void _onMessage(JSUint8Array data) {
    // Each postMessage event is one packet — message boundaries are
    // preserved by the underlying MessageChannel.
    onPacket(data.toDart);
  }

  @override
  bool get isLocalConnection => true;

  @override
  int get defaultReconnectIntervalMs => 10000;

  @override
  void send(Uint8List packet) {
    // JavaScript selects the converted array's own buffer for transfer.
    // Converting packet.buffer separately would create another copy on Wasm.
    jsSend(address, packet.toJS);
  }

  @override
  void disconnect() {
    jsDisconnect(address);
  }
}
