import 'package:flutter/foundation.dart';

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

  /// Runs the WebAuth method [name] that Python called. In an embedded app,
  /// every method fails with `unsupported_platform`, and `cancel` does nothing.
  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    // Method name only: args can carry an authorization URL with
    // sensitive query parameters (e.g. login_hint).
    debugPrint("WebAuthService.$name");
    if (control.backend.isEmbedded) {
      // A guest app shares its host's sign-in machinery: on the web the
      // page, the popup and the BroadcastChannel; on Android and iOS the
      // app's callback scheme and its one pending native session. Python's
      // WebAuth.start() refuses this too, but a guest's Python can call these
      // methods directly, so they are refused here: a guest can neither catch
      // the host's callback nor cancel its sign-in. Desktop guests sign in
      // through their own Python's loopback port and never call these.
      if (name == "cancel") {
        return null;
      }
      return {
        'error': 'unsupported_platform',
        'error_description': 'WebAuth is not supported in an embedded Flet '
            'app: the host owns the sign-in callback, so the host must '
            'handle authentication.',
      };
    }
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
        return _authenticate(args);
      case "open_popup":
        // page.login()'s server-callback path: only the popup, with the
        // same prompt when the browser blocks it; the server gets the
        // redirect.
        if (kIsWeb) {
          return web_auth_impl.openPopupOnWeb(
            url: args["url"]?.toString() ?? "",
            promptContext: () =>
                control.backend.pageNavigatorKey?.currentContext,
          );
        }
        return {
          'error': 'unsupported_platform',
          'error_description': 'Opening a sign-in popup is web-only.',
        };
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

  /// Runs a sign-in with the platform's mechanism: the popup on the web, the
  /// native session on Android and iOS.
  Future<Map<String, dynamic>> _authenticate(dynamic args) {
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
        // For the "Continue to sign in" prompt, when the browser blocks the
        // popup.
        promptContext: () => control.backend.pageNavigatorKey?.currentContext,
      );
    }
    return web_auth_native.authenticateOnNative(args: args);
  }

  @override
  void dispose() {
    debugPrint("WebAuthService(${control.id}).dispose()");
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
