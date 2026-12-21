import 'dart:typed_data';

/// [value] as text for a log line, with every byte buffer in it shown as its
/// length (`<16777216 bytes>`) rather than each byte.
///
/// The string is built even when `debugPrint` prints nothing (release
/// builds), so formatting a `FileStorage` write of 16 MB byte by byte cost
/// seconds and a string of about 60 MB.
String logValue(Object? value) => _shorten(value).toString();

Object? _shorten(Object? value) {
  if (value is Uint8List) return "<${value.length} bytes>";
  if (value is Map) {
    return value.map((k, v) => MapEntry(k, _shorten(v)));
  }
  if (value is List) return value.map(_shorten).toList();
  return value;
}
