import 'dart:async';

import 'package:flet/flet.dart';
import 'package:flet_webview/flet_webview.dart';
import 'package:flet_webview/src/utils/platform_controller.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:webview_all_linux/webview_all_linux.dart';
// Use the plugin's test hook to avoid creating a native WKWebViewConfiguration.
// ignore: implementation_imports
import 'package:webview_all_wkwebview/src/common/web_kit.g.dart';
import 'package:webview_all_wkwebview/webview_all_wkwebview.dart';
import 'package:webview_platform_interface/webview_platform_interface.dart';

class _Configuration extends Fake implements WKWebViewConfiguration {
  @override
  Future<void> setAllowsInlineMediaPlayback(bool allow) async {}

  @override
  Future<void> setMediaTypesRequiringUserActionForPlayback(
    AudiovisualMediaType type,
  ) async {}
}

class _Controller extends PlatformWebViewController {
  _Controller(super.params) : super.implementation();

  Completer<void>? pendingDelegate;
  LinuxNavigationDelegate? delegate;
  Uri? url;

  @override
  Future<void> setPlatformNavigationDelegate(
    PlatformNavigationDelegate handler,
  ) async {
    delegate = handler as LinuxNavigationDelegate;
    await pendingDelegate?.future;
  }

  @override
  Future<void> setJavaScriptMode(JavaScriptMode mode) async {}

  @override
  Future<void> enableZoom(bool enabled) async {}

  @override
  Future<void> loadRequest(LoadRequestParams params) async {
    url = params.uri;
  }

  @override
  Future<String?> currentUrl() async => url?.toString();
}

class _PlatformWidget extends PlatformWebViewWidget {
  _PlatformWidget(super.params) : super.implementation();

  @override
  Widget build(BuildContext context) => const SizedBox();
}

class _Platform extends WebViewPlatform {
  late _Controller controller;

  @override
  PlatformWebViewController createPlatformWebViewController(
    PlatformWebViewControllerCreationParams params,
  ) => controller = _Controller(params);

  @override
  PlatformWebViewWidget createPlatformWebViewWidget(
    PlatformWebViewWidgetCreationParams params,
  ) => _PlatformWidget(params);

  @override
  PlatformNavigationDelegate createPlatformNavigationDelegate(
    PlatformNavigationDelegateCreationParams params,
  ) => LinuxNavigationDelegate(params);
}

void main() {
  late _Platform platform;
  late FletBackend backend;

  setUp(() {
    WebViewPlatform.instance = platform = _Platform();
    backend = FletBackend(
      pageUri: Uri.parse('http://localhost'),
      assetsDir: '',
      extensions: [],
      multiView: false,
    );
  });

  Control view(int id) => Control(
    id: id,
    type: 'WebView',
    properties: {'url': 'https://example.org/$id'},
    backend: backend,
  );

  Future<void> show(WidgetTester tester, Control control) => tester.pumpWidget(
    Directionality(
      textDirection: TextDirection.ltr,
      child: Extension().createWidget(const ValueKey('browser'), control)!,
    ),
  );

  test('inline playback is opt-in and keeps WebKit autoplay defaults', () {
    WebViewPlatform.instance = WebKitWebViewPlatform();
    PigeonOverrides.wKWebViewConfiguration_new = ({dynamic observeValue}) =>
        _Configuration();
    addTearDown(PigeonOverrides.pigeon_reset);

    expect(
      createPlatformCreationParams(),
      isNot(isA<WebKitWebViewControllerCreationParams>()),
    );
    final params =
        createPlatformCreationParams(allowsInlineMediaPlayback: true)
            as WebKitWebViewControllerCreationParams;
    expect(params.allowsInlineMediaPlayback, isTrue);
    expect(params.mediaTypesRequiringUserAction, {
      PlaybackMediaTypes.audio,
      PlaybackMediaTypes.video,
    });
  });

  test('other platforms ignore inline playback', () {
    expect(
      createPlatformCreationParams(allowsInlineMediaPlayback: true),
      isNot(isA<WebKitWebViewControllerCreationParams>()),
    );
  });

  testWidgets(
    'a replacement with the same user key owns its view and listener',
    (tester) async {
      final first = view(1);
      await show(tester, first);
      final firstController = platform.controller;
      expect(first.hasInvokeMethodListeners, isTrue);

      final second = view(2);
      await show(tester, second);
      expect(first.hasInvokeMethodListeners, isFalse);
      expect(second.hasInvokeMethodListeners, isTrue);
      expect(platform.controller, isNot(same(firstController)));
      expect(
        await second.invokeMethod(
          'get_current_url',
          {},
          const Duration(seconds: 1),
        ),
        'https://example.org/2',
      );
    },
  );

  testWidgets(
    'removing a view cancels queued updates and ignores late events',
    (tester) async {
      final control = view(1);
      await show(tester, control);
      await tester.pump();
      final controller = platform.controller;
      final pending = controller.pendingDelegate = Completer<void>();
      control.properties.addAll({
        'prevent_links': ['https://example.net'],
        'url': 'https://example.org/new',
      });
      await show(tester, control);
      // A method queued behind this change must also observe the removal.
      final invocation = expectLater(
        control.invokeMethod('get_current_url', {}, const Duration(seconds: 1)),
        throwsA(isA<StateError>()),
      );

      await tester.pumpWidget(const SizedBox());
      pending.complete();
      await tester.pump();
      await invocation;
      controller.delegate!.handlePageFinished('https://example.org/1');
      expect(controller.url.toString(), 'https://example.org/1');
      expect(tester.takeException(), isNull);
    },
  );
}
