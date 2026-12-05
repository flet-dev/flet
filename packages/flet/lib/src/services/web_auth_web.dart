import 'dart:async';
import 'dart:js_interop';

import 'package:material_ui/material_ui.dart';
import 'package:web/web.dart' as web;

import '../utils/launch_url.dart';
import '../utils/platform_utils_web.dart';

const _channelName = 'flet_web_auth';
const _callbackFileName = 'web_auth_callback.html';

Completer<Map<String, dynamic>>? _activeCompleter;

/// The server-callback popup waiting on its "Continue to sign in" prompt.
Completer<Map<String, dynamic>>? _activePopupCompleter;

const _cancelled = {
  'error': 'cancelled',
  'error_description': 'WebAuth cancelled.',
};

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

const _popupBlocked = {
  'error': 'popup_blocked',
  'error_description':
      'The sign-in popup was blocked by the browser. Allow popups for this '
          'site and try again.',
};

/// Open [url] in a popup and wait for the OAuth callback via BroadcastChannel.
///
/// Nothing is awaited before the popup opens, so a call made from a gesture
/// (a client action) opens it while the browser still allows that. When the
/// browser blocks it anyway (Safari, after the click went through Python),
/// [promptContext] gives a context under the page's navigator, and a small
/// dialog asks the user to continue: its button opens the popup from a fresh
/// tap. Without one, the call fails with `popup_blocked`.
Future<Map<String, dynamic>> authenticateOnWeb({
  required String url,
  required String redirectUrl,
  double? timeoutSeconds,
  Map<String, String>? expect,
  BuildContext? Function()? promptContext,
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

  void Function()? closePrompt;
  try {
    final opened = openPopupBrowserWindow(url, 'flet_oauth_signin', 1200, 800);
    if (!opened) {
      final context = promptContext?.call();
      if (context == null || !context.mounted) {
        return _popupBlocked;
      }
      closePrompt = _promptToOpen(context, url, completer);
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
    closePrompt?.call();
    channel.removeEventListener('message', listener);
    channel.close();
    if (identical(_activeCompleter, completer)) {
      _activeCompleter = null;
    }
  }
}

/// Open [url] in the sign-in popup and return once it is open, without
/// waiting for a callback: `page.login()`'s server-callback path, where the
/// server receives the redirect. A blocked popup gets the same prompt as in
/// [authenticateOnWeb]. A newer call, or [cancelWebAuth], ends a prompt
/// still waiting with `cancelled`.
Future<Map<String, dynamic>> openPopupOnWeb({
  required String url,
  BuildContext? Function()? promptContext,
}) async {
  if (!isOpenableWebUrl(url)) {
    return {
      'error': 'invalid_url',
      'error_description': 'Sign-in URL cannot be opened on web: $url',
    };
  }
  _completeIfPending(_activePopupCompleter, _cancelled);
  if (openPopupBrowserWindow(url, 'flet_oauth_signin', 1200, 800)) {
    return {'opened': true};
  }
  final context = promptContext?.call();
  if (context == null || !context.mounted) {
    return _popupBlocked;
  }
  final completer = Completer<Map<String, dynamic>>();
  _activePopupCompleter = completer;
  final close = _promptToOpen(context, url, completer,
      onOpened: () => _completeIfPending(completer, {'opened': true}));
  try {
    return await completer.future;
  } finally {
    close();
    if (identical(_activePopupCompleter, completer)) {
      _activePopupCompleter = null;
    }
  }
}

/// Completes [completer] with [result], unless it is null or already done.
void _completeIfPending(
    Completer<Map<String, dynamic>>? completer, Map<String, dynamic> result) {
  if (completer != null && !completer.isCompleted) {
    completer.complete(result);
  }
}

/// Shows "Continue to sign in" over the app; returns a function that closes
/// it, for when the sign-in ends some other way (cancelled, timed out).
void Function() _promptToOpen(
    BuildContext context, String url, Completer<Map<String, dynamic>> completer,
    {void Function()? onOpened}) {
  var showing = true;
  NavigatorState? navigator;

  void close() {
    if (showing) {
      showing = false;
      navigator?.pop();
    }
  }

  showDialog<void>(
    context: context,
    barrierDismissible: false,
    builder: (dialogContext) {
      navigator = Navigator.of(dialogContext);
      if (!showing) {
        // The sign-in ended before the dialog was first built.
        WidgetsBinding.instance.addPostFrameCallback((_) => navigator?.pop());
      }
      return AlertDialog(
        title: const Text('Continue to sign in'),
        content: const Text(
            'Your browser blocked the sign-in window. Continue to open it.'),
        actions: [
          TextButton(
            onPressed: () {
              close();
              if (!completer.isCompleted) {
                completer.complete({
                  'error': 'cancelled',
                  'error_description': 'Sign-in cancelled.',
                });
              }
            },
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () {
              // Inside this tap the browser allows the popup: open it before
              // anything else.
              final opened =
                  openPopupBrowserWindow(url, 'flet_oauth_signin', 1200, 800);
              close();
              if (!opened) {
                if (!completer.isCompleted) completer.complete(_popupBlocked);
              } else {
                onOpened?.call();
              }
            },
            child: const Text('Continue'),
          ),
        ],
      );
    },
  ).whenComplete(() => showing = false);
  return close;
}

/// Ends the pending sign-in and any popup prompt still waiting, both with
/// `cancelled`.
Future<void> cancelWebAuth() async {
  _completeIfPending(_activeCompleter, _cancelled);
  _completeIfPending(_activePopupCompleter, _cancelled);
}
