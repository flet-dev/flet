import 'dart:io';

import 'package:webview_all/webview_all.dart';
import 'package:webview_all_android/webview_all_android.dart';
import 'package:webview_all_linux/webview_all_linux.dart';
import 'package:webview_all_windows/webview_all_windows.dart';
import 'package:webview_all_wkwebview/webview_all_wkwebview.dart';

/// Creation params for the registered platform implementation.
///
/// WebKitGTK reads `allowFileAccessFromFileUrls` once, when a document's
/// security context is created, so it has to be set before the first load.
/// Without it a local page still resolves sibling images, stylesheets and
/// classic scripts, but `fetch`, XHR, ES modules, `@font-face` and
/// `localStorage` fail because its origin serialises as "null".
/// `allowUniversalAccessFromFileUrls` stays off: it would give local pages
/// access to every origin.
///
/// WebKit reads `allowsInlineMediaPlayback` once, when the webview is created.
/// Without it iOS plays every video fullscreen, camera previews included, even
/// one marked `playsinline`. With it the page decides, as in Safari: a video
/// without `playsinline` still opens fullscreen. macOS has no such setting, and
/// the plugin ignores it there.
///
/// [sandboxed] applies to the web only.
PlatformWebViewControllerCreationParams createPlatformCreationParams({
  bool sandboxed = false,
}) {
  if (WebViewPlatform.instance is WebKitWebViewPlatform) {
    return WebKitWebViewControllerCreationParams(
      allowsInlineMediaPlayback: true,
    );
  }
  if (WebViewPlatform.instance is LinuxWebViewPlatform) {
    return const LinuxWebViewControllerCreationParams(
      allowFileAccessFromFileUrls: true,
      allowUniversalAccessFromFileUrls: false,
    );
  }
  return const PlatformWebViewControllerCreationParams();
}

/// Grants the underlying webview permission to read `file://` URLs.
///
/// Only Android needs this: `WebSettings.allowFileAccess` defaults to `false`
/// when the app targets API 30 or above, and `loadDataWithBaseURL` does not
/// enable it, so local sub-resources of HTML loaded with a `file://` base URL
/// fail with `net::ERR_ACCESS_DENIED`.
Future<void> allowFileAccess(WebViewController controller) async {
  final platform = controller.platform;
  if (platform is AndroidWebViewController) {
    await platform.setAllowFileAccess(true);
  }
}

/// Loads the local file at [absoluteFilePath].
///
/// On Windows the file is opened from its `file:///` URL instead of with
/// [WebViewController.loadFile], so that the page keeps its `localStorage`.
/// `webview_all_windows` serves `loadFile` from a virtual host with a random
/// name per controller, which gives the page a new origin, and empty storage,
/// in every new WebView and on every app start. The `file:` origin has a limit:
/// `fetch`, XHR and JavaScript modules cannot read local files from it.
///
/// Throws an [ArgumentError] for a relative or missing path, as `loadFile`
/// does on Windows and Linux.
Future<void> loadLocalFile(
  WebViewController controller,
  String absoluteFilePath,
) async {
  if (controller.platform is! WindowsWebViewController) {
    return controller.loadFile(absoluteFilePath);
  }
  final file = File(absoluteFilePath);
  if (!file.isAbsolute) {
    throw ArgumentError.value(
      absoluteFilePath,
      "absoluteFilePath",
      "File path must be absolute.",
    );
  }
  if (!file.existsSync()) {
    throw ArgumentError.value(
      absoluteFilePath,
      "absoluteFilePath",
      "File does not exist.",
    );
  }
  await controller.loadRequest(Uri.file(absoluteFilePath, windows: true));
}

/// Releases the native webview behind [controller].
///
/// Windows and Linux keep a WebView2 browser process set or a WebKitGTK web
/// process alive per controller until it is disposed, and `dispose()` is not
/// part of the app-facing `WebViewController`.
Future<void> disposePlatformController(WebViewController controller) async {
  final platform = controller.platform;
  if (platform is WindowsWebViewController) {
    await platform.dispose();
  } else if (platform is LinuxWebViewController) {
    await platform.dispose();
  }
}
