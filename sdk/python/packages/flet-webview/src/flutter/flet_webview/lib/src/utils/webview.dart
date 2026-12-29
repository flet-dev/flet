import 'package:flet/flet.dart';
import 'package:webview_all/webview_all.dart';

LoadRequestMethod? parseLoadRequestMethod(
  String? value, [
  LoadRequestMethod? defaultValue,
]) {
  return parseEnum(LoadRequestMethod.values, value, defaultValue);
}

JavaScriptMode? parseJavaScriptMode(
  String? value, [
  JavaScriptMode? defaultValue,
]) {
  return parseEnum(JavaScriptMode.values, value, defaultValue);
}

/// Converts [cookie] to the fields of Python's `WebViewCookie`.
Map<String, dynamic> webViewCookieToMap(WebViewCookie cookie) {
  final expires = cookie.expires;
  // Python's `datetime` has no years after 9999. The start of the last day can
  // still be converted to every time zone.
  final latest = DateTime.utc(9999, 12, 31);
  return {
    "name": cookie.name,
    "value": cookie.value,
    "domain": cookie.domain,
    "path": cookie.path,
    "expires": expires != null && expires.isAfter(latest) ? latest : expires,
    "is_secure": cookie.isSecure,
    "is_http_only": cookie.isHttpOnly,
  };
}
