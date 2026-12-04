import 'package:flutter/services.dart';

const _channel = MethodChannel('dev.flet/web_auth');

/// Whether [callbackUrl] is the redirect to [redirectUrl]: the same scheme,
/// host, port and path, and every [expect] entry present with exactly that
/// value (query string first, then fragment).
bool _matchesCallback(
    String callbackUrl, String redirectUrl, Map<dynamic, dynamic>? expect) {
  final callback = Uri.tryParse(callbackUrl);
  final redirect = Uri.tryParse(redirectUrl);
  if (callback == null || redirect == null) {
    return false;
  }
  if (callback.scheme != redirect.scheme ||
      callback.host != redirect.host ||
      callback.port != redirect.port ||
      callback.path != redirect.path) {
    return false;
  }
  if (expect != null) {
    Map<String, String> fragmentParams;
    try {
      fragmentParams = Uri.splitQueryString(callback.fragment);
    } catch (_) {
      fragmentParams = const {};
    }
    for (final entry in expect.entries) {
      final value =
          callback.queryParameters[entry.key] ?? fragmentParams[entry.key];
      if (value != entry.value) {
        return false;
      }
    }
  }
  return true;
}

/// Runs a sign-in in the native session (Auth Tab or Custom Tab on Android,
/// `ASWebAuthenticationSession` on iOS) and returns its `callback_url`, or an
/// `error` and `error_description`.
Future<Map<String, dynamic>> authenticateOnNative({
  required dynamic args,
}) async {
  try {
    final result = await _channel.invokeMethod<Map>("authenticate", {
      "url": args["url"],
      "redirect_url": args["redirect_url"],
      "callback_scheme": args["callback_scheme"],
      "ephemeral": args["ephemeral"] == true,
      "timeout": args["timeout"],
      "expect": args["expect"],
    });
    if (result == null) {
      return {
        "error": "authenticate_failed",
        "error_description": "Native WebAuth returned null.",
      };
    }
    final map = Map<String, dynamic>.from(result);
    // Filter before completing the Python-visible result: a callback that
    // is not ours must never be reported as this session's success. Android's
    // redirect activity already ignores those and keeps waiting; the iOS
    // sheet and the Auth Tab have ended at their redirect, so it can only
    // be reported as invalid_callback.
    final callbackUrl = map["callback_url"]?.toString();
    if (callbackUrl != null &&
        !_matchesCallback(callbackUrl, args["redirect_url"]?.toString() ?? "",
            args["expect"] is Map ? args["expect"] as Map : null)) {
      return {
        "error": "invalid_callback",
        "error_description":
            "WebAuth callback did not match the session redirect URL or "
                "expected parameters.",
      };
    }
    return map;
  } on PlatformException catch (e) {
    return {
      "error": e.code,
      "error_description": e.message ?? e.code,
    };
  }
}

/// Ask the native plugin for the WebAuth callback scheme that `flet build`
/// registered in the app at build time (Android manifest meta-data /
/// iOS `FletWebAuthCallbackScheme` Info.plist key).
Future<Map<String, dynamic>> resolveMobileCallbackScheme() async {
  try {
    final result = await _channel.invokeMethod<dynamic>("get_callback_scheme");
    if (result is Map) {
      final map = Map<String, dynamic>.from(result);
      final scheme = map["callback_scheme"]?.toString();
      if (scheme != null && scheme.isNotEmpty) {
        return {"callback_scheme": scheme};
      }
      if (map["error"] != null) {
        return map;
      }
    } else if (result is String && result.isNotEmpty) {
      return {"callback_scheme": result};
    }
    return {
      "error": "callback_scheme_unavailable",
      "error_description":
          "No WebAuth callback scheme was registered at build time.",
    };
  } on PlatformException catch (e) {
    return {
      "error": "callback_scheme_unavailable",
      "error_description": e.message ?? e.code,
    };
  }
}

/// Cancels the pending native sign-in, if any; ignores errors.
Future<void> cancelOnNative() async {
  try {
    await _channel.invokeMethod("cancel");
  } catch (_) {}
}
