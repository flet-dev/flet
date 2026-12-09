import 'package:flutter/widgets.dart';

/// Off the web: fails with `unsupported_platform`.
Future<Map<String, dynamic>> authenticateOnWeb({
  required String url,
  required String redirectUrl,
  double? timeoutSeconds,
  Map<String, String>? expect,
  BuildContext? Function()? promptContext,
}) async {
  return {
    'error': 'unsupported_platform',
    'error_description': 'WebAuth web helper is only available on web.',
  };
}

/// Off the web: fails with `unsupported_platform`.
Map<String, dynamic> resolveWebRedirectUrl({String? overrideUrl}) {
  return {
    'error': 'unsupported_platform',
    'error_description': 'WebAuth web helper is only available on web.',
  };
}

/// Off the web: fails with `unsupported_platform`.
Future<Map<String, dynamic>> openPopupOnWeb({
  required String url,
  BuildContext? Function()? promptContext,
}) async {
  return {
    'error': 'unsupported_platform',
    'error_description': 'WebAuth web helper is only available on web.',
  };
}

/// Off the web: does nothing.
Future<void> cancelWebAuth() async {}
