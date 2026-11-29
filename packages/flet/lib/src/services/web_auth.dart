import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

import '../flet_service.dart';
import 'web_auth_native.dart' as web_auth_native;
import 'web_auth_stub.dart'
    if (dart.library.js_interop) 'web_auth_web.dart' as web_auth_impl;

/// Opens a sign-in URL and returns the redirect callback URL (no OAuth logic).
class WebAuthService extends FletService {
  WebAuthService({required super.control});

  @override
  void init() {
    super.init();
    debugPrint("WebAuthService(${control.id}).init");
    control.addInvokeMethodListener(_invokeMethod);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    debugPrint("WebAuthService.$name($args)");
    switch (name) {
      case "authenticate":
        if (kIsWeb) {
          final timeout = args["timeout"];
          return web_auth_impl.authenticateOnWeb(
            url: args["url"]?.toString() ?? "",
            redirectUrl: args["redirect_url"]?.toString() ?? "",
            timeoutSeconds: timeout is num ? timeout.toDouble() : null,
          );
        }
        return web_auth_native.authenticateOnNative(args: args);
      case "cancel":
        if (kIsWeb) {
          await web_auth_impl.cancelWebAuth();
          return null;
        }
        await web_auth_native.cancelOnNative();
        return null;
      default:
        throw Exception("Unknown WebAuth method: $name");
    }
  }

  @override
  void dispose() {
    debugPrint("WebAuthService(${control.id}).dispose()");
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
