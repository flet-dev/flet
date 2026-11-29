import 'package:flutter/services.dart';

const _channel = MethodChannel('dev.flet/web_auth');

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
    });
    if (result == null) {
      return {
        "error": "authenticate_failed",
        "error_description": "Native WebAuth returned null.",
      };
    }
    return Map<String, dynamic>.from(result);
  } on PlatformException catch (e) {
    return {
      "error": e.code,
      "error_description": e.message ?? e.code,
    };
  }
}

Future<void> cancelOnNative() async {
  try {
    await _channel.invokeMethod("cancel");
  } catch (_) {}
}
