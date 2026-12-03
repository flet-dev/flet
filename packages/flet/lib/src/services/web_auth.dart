import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

import '../flet_service.dart';
import 'web_auth_native.dart' as web_auth_native;
import 'web_auth_stub.dart' if (dart.library.js_interop) 'web_auth_web.dart'
    as web_auth_impl;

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
    // Method name only: args can carry an authorization URL with
    // sensitive query parameters (e.g. login_hint).
    debugPrint("WebAuthService.$name");
    switch (name) {
      case "resolve_web_redirect_url":
        if (kIsWeb) {
          return web_auth_impl.resolveWebRedirectUrl(
            overrideUrl: args["web_redirect_url"]?.toString(),
          );
        }
        return {
          'error': 'unsupported_platform',
          'error_description': 'WebAuth redirect resolution is web-only.',
        };
      case "resolve_mobile_callback_scheme":
        if (kIsWeb) {
          return {
            'error': 'unsupported_platform',
            'error_description':
                'Mobile callback scheme resolution is not available on web.',
          };
        }
        return web_auth_native.resolveMobileCallbackScheme();
      case "authenticate":
        if (kIsWeb) {
          final timeout = args["timeout"];
          final rawExpect = args["expect"];
          return web_auth_impl.authenticateOnWeb(
            url: args["url"]?.toString() ?? "",
            redirectUrl: args["redirect_url"]?.toString() ?? "",
            timeoutSeconds: timeout is num ? timeout.toDouble() : null,
            expect: rawExpect is Map
                ? rawExpect.map((k, v) => MapEntry(k.toString(), v.toString()))
                : null,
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
