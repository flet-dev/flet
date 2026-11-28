import 'dart:async';
import 'dart:js_interop';

import 'package:web/web.dart' as web;

import '../utils/platform_utils_web.dart';

const _channelName = 'flet_web_auth';

/// Open [url] in a popup and wait for the OAuth callback via BroadcastChannel.
Future<Map<String, dynamic>> authenticateOnWeb({
  required String url,
  required String redirectUrl,
  double? timeoutSeconds,
}) async {
  final timeout = Duration(
    milliseconds: ((timeoutSeconds ?? 300) * 1000).round(),
  );
  final channel = web.BroadcastChannel(_channelName);
  final completer = Completer<Map<String, dynamic>>();

  final listener = ((web.Event event) {
    if (completer.isCompleted) {
      return;
    }
    final messageEvent = event as web.MessageEvent;
    final data = messageEvent.data?.dartify();
    String? callbackUrl;
    if (data is Map) {
      callbackUrl = data['callback_url']?.toString();
    } else if (data is String) {
      callbackUrl = data;
    }
    if (callbackUrl == null || callbackUrl.isEmpty) {
      completer.complete({
        'error': 'authenticate_failed',
        'error_description':
            'WebAuth BroadcastChannel message had no callback_url.',
      });
      return;
    }
    completer.complete({'callback_url': callbackUrl});
  }).toJS;

  channel.addEventListener('message', listener);

  try {
    openPopupBrowserWindow(url, 'flet_oauth_signin', 1200, 800);
    return await completer.future.timeout(
      timeout,
      onTimeout: () => {
        'error': 'timeout',
        'error_description':
            'WebAuth timed out waiting for OAuth callback (${timeout.inSeconds}s).',
      },
    );
  } finally {
    channel.removeEventListener('message', listener);
    channel.close();
  }
}

Future<void> cancelWebAuth() async {
  // Popup close is best-effort; BroadcastChannel waiter times out or completes.
}
