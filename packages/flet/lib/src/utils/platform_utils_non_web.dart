import 'uri.dart';

bool isProgressiveWebApp() {
  return false;
}

String getWebsocketEndpointPath(String uriPath) {
  return getWebsocketEndpointPathFromUriPath(uriPath);
}

String getFletRouteUrlStrategy() {
  return "";
}

String getAssetsDir() {
  return "";
}

String getStoragePrefix() {
  return "";
}

bool getIsolatedPython() => false;

String? getWebAppBaseUrl() => null;

bool isPyodideMode() {
  return false;
}

bool isMultiView() {
  return false;
}

Map<dynamic, dynamic> getViewInitialData(int viewId) {
  return {};
}

bool openPopupBrowserWindow(
    String url, String windowName, int minWidth, int minHeight) {
  return false;
}

bool isGestureGatedDialogBlocked() {
  return false;
}
