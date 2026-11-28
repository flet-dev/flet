Future<Map<String, dynamic>> authenticateOnWeb({
  required String url,
  required String redirectUrl,
  double? timeoutSeconds,
}) async {
  return {
    'error': 'unsupported_platform',
    'error_description': 'WebAuth web helper is only available on web.',
  };
}

Future<void> cancelWebAuth() async {}
