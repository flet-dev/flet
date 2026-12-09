// ignore: avoid_web_libraries_in_flutter
import 'dart:js_interop';
import 'dart:ui_web';

import 'package:web/web.dart' as web;

import 'strings.dart';

bool isProgressiveWebApp() {
  return web.window.matchMedia('(display-mode: standalone)').matches ||
      web.window.matchMedia('(display-mode: fullscreen)').matches ||
      web.window.matchMedia('(display-mode: minimal-ui)').matches;
}

String getWebsocketEndpointPath(String uriPath) {
  return fletJS?.webSocketEndpoint.trimSymbol("/") ?? "ws";
}

String getFletRouteUrlStrategy() {
  return fletJS?.routeUrlStrategy ?? "";
}

String getAssetsDir() {
  return fletJS?.assetsDir ?? "";
}

/// Whether the page asks for the top-level app's Python to run isolated
/// (`window.flet.isolated`); see [FletBackend.isolated].
bool getIsolatedPython() {
  return fletJS?.isolated ?? false;
}

/// The top-level app's SharedPreferences key prefix, from
/// `window.flet.storagePrefix`. Set by the page that hosts the app (the app's
/// own Python runs in a worker and can't change it).
String getStoragePrefix() {
  return fletJS?.storagePrefix ?? "";
}

/// The web app's base URL as an absolute URL, such as `https://example.com/app/`:
/// where the build put `index.html`, `version.json` and `assets/`. Resolved
/// from the engine's asset base (`assetBase`, `"/"` by default) against the
/// page's address.
String getWebAppBaseUrl() {
  final base =
      assetManager.getAssetUrl("").replaceAll("${assetManager.assetsDir}/", "");
  return Uri.base.resolve(base).toString();
}

bool isPyodideMode() {
  return fletJS?.pyodide == true;
}

bool isMultiView() {
  return fletJS?.multiView == true;
}

String? getHeadMetaContent(String metaName) {
  var meta = web.document.head?.querySelector("meta[name='$metaName']");
  return meta?.attributes.getNamedItem("content")?.value;
}

Map<dynamic, dynamic> getViewInitialData(int viewId) {
  return (views.getInitialData(viewId)?.dartify() ?? {}) as Map;
}

@JS()
@anonymous
@staticInterop
class FletJS {
  external factory FletJS();
}

extension FletJSExtension on FletJS {
  external bool get pyodide;
  external bool get multiView;
  external bool get noCdn;
  external String get webSocketEndpoint;
  external String get routeUrlStrategy;
  external String? get canvasKitBaseUrl;
  external String get pyodideUrl;
  external String get webRenderer;
  external String? get appPackageUrl;
  external String? get assetsDir;
  external String? get storagePrefix;
  external bool? get isolated;
}

@JS('flet')
external FletJS? get fletJS;

/// Opens a popup window; returns `false` when the browser blocked it.
bool openPopupBrowserWindow(
    String url, String windowName, int width, int height) {
  int screenWidth = web.window.screen.width;
  int screenHeight = web.window.screen.height;
  final dualScreenLeft = web.window.screenLeft < 0 ? -screenWidth : 0;
  var toolbarHeight = web.window.outerHeight - web.window.innerHeight;
  //var width = max(minWidth, screenWidth - 300);
  //var height = max(minHeight, screenHeight - 300);
  var left = (screenWidth / 2) - (width / 2) + dualScreenLeft;
  var top = (screenHeight / 2) - (height / 2) - toolbarHeight;
  final window = web.window.open(url, windowName,
      "top=$top,left=$left,width=$width,height=$height,scrollbars=yes");
  return window != null;
}

/// Whether the browser will refuse to open a gesture-gated dialog, such as a
/// file picker, right now.
///
/// Only reports `true` when that is certain: an Apple (WebKit) browser that
/// says no user activation is live. Chrome and Firefox let a page click a file
/// input outside a gesture, so they are never reported as blocked - guessing
/// there would break apps that work today.
bool isGestureGatedDialogBlocked() {
  try {
    if (!web.window.navigator.vendor.startsWith("Apple")) return false;
    return !web.window.navigator.userActivation.isActive;
  } catch (_) {
    // userActivation is unsupported on older browsers - never guess.
    return false;
  }
}
