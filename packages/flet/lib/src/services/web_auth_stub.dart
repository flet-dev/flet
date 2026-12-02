Future<Map<String, dynamic>> authenticateOnWeb({
  required String url,
  required String redirectUrl,
  double? timeoutSeconds,
  Map<String, String>? expect,
}) async {
  return {
    'error': 'unsupported_platform',
    'error_description': 'WebAuth web helper is only available on web.',
  };
}

Map<String, dynamic> resolveWebRedirectUrl({String? overrideUrl}) {
  return {
    'error': 'unsupported_platform',
    'error_description': 'WebAuth web helper is only available on web.',
  };
}

Future<void> cancelWebAuth() async {}
