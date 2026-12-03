import 'dart:async';
import 'dart:js_interop';

import 'package:web/web.dart' as web;

import '../utils/launch_url.dart';
import '../utils/platform_utils_web.dart';

const _channelName = 'flet_web_auth';
const _callbackFileName = 'web_auth_callback.html';

Completer<Map<String, dynamic>>? _activeCompleter;

/// A page's path as hosts with "clean URLs" may serve it: without a trailing
/// slash or `.html`. Such a host sends `/web_auth_callback.html?…` on to
/// `/web_auth_callback?…`, and the callback page then posts that URL.
String _pagePath(String path) {
  var page = path;
  while (page.endsWith('/')) {
    page = page.substring(0, page.length - 1);
  }
  return page.endsWith('.html') ? page.substring(0, page.length - 5) : page;
}

/// Whether [callbackUrl] is the callback [redirectUrl] waits for.
///
/// Scheme, host, port and path must match (the path with or without `.html`
/// and a trailing slash), and every `expect` entry must be present with
/// exactly that value (query string first, then fragment).
bool _matchesCallback(
    String callbackUrl, String redirectUrl, Map<String, String>? expect) {
  final callback = Uri.tryParse(callbackUrl);
  final redirect = Uri.tryParse(redirectUrl);
  if (callback == null || redirect == null) {
    return false;
  }
  if (callback.scheme != redirect.scheme ||
      callback.host != redirect.host ||
      callback.port != redirect.port ||
      _pagePath(callback.path) != _pagePath(redirect.path)) {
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

/// Resolve the web redirect URL from the browser.
///
/// With no override, it is `<browser origin + app base path>/`
/// `web_auth_callback.html` (via [getWebAppBaseUrl], so sub-path and
/// Pyodide publishes work). An override must be on the app's own origin —
/// anything else fails immediately, because the BroadcastChannel callback
/// could never reach this page from another origin.
Map<String, dynamic> resolveWebRedirectUrl({String? overrideUrl}) {
  if (overrideUrl == null || overrideUrl.isEmpty) {
    final base = Uri.parse(getWebAppBaseUrl());
    return {'redirect_url': base.resolve(_callbackFileName).toString()};
  }
  final override = Uri.tryParse(overrideUrl);
  final page = Uri.base;
  if (override == null ||
      !override.hasScheme ||
      override.host.isEmpty ||
      override.scheme != page.scheme ||
      override.host != page.host ||
      override.port != page.port) {
    return {
      'error': 'invalid_redirect_url',
      'error_description':
          'web_redirect_url must be on the app\'s own origin ($page).',
    };
  }
  return {'redirect_url': overrideUrl};
}

/// Open [url] in a popup and wait for the OAuth callback via BroadcastChannel.
Future<Map<String, dynamic>> authenticateOnWeb({
  required String url,
  required String redirectUrl,
  double? timeoutSeconds,
  Map<String, String>? expect,
}) async {
  if (!isOpenableWebUrl(url)) {
    return {
      'error': 'invalid_url',
      'error_description': 'WebAuth URL cannot be opened on web: $url',
    };
  }
  if (_activeCompleter != null && !_activeCompleter!.isCompleted) {
    return {
      'error': 'concurrent_authenticate',
      'error_description': 'Another WebAuth call is in progress.',
    };
  }
  final timeout = Duration(
    milliseconds: ((timeoutSeconds ?? 300) * 1000).round(),
  );
  final channel = web.BroadcastChannel(_channelName);
  final completer = Completer<Map<String, dynamic>>();
  _activeCompleter = completer;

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
    // Malformed messages and callbacks that are not ours are ignored;
    // the wait continues for a matching one.
    if (callbackUrl == null || callbackUrl.isEmpty) {
      return;
    }
    if (!_matchesCallback(callbackUrl, redirectUrl, expect)) {
      return;
    }
    completer.complete({'callback_url': callbackUrl});
  }).toJS;

  channel.addEventListener('message', listener);

  try {
    final opened = openPopupBrowserWindow(url, 'flet_oauth_signin', 1200, 800);
    if (!opened) {
      return {
        'error': 'popup_blocked',
        'error_description':
            'The sign-in popup was blocked by the browser. Allow popups '
                'for this site and try again.',
      };
    }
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
    if (identical(_activeCompleter, completer)) {
      _activeCompleter = null;
    }
  }
}

Future<void> cancelWebAuth() async {
  final completer = _activeCompleter;
  if (completer != null && !completer.isCompleted) {
    completer.complete({
      'error': 'cancelled',
      'error_description': 'WebAuth cancelled.',
    });
  }
}
