import 'package:flutter/foundation.dart';

/// Whether to format payloads for debug logs. Packaged apps can opt in
/// with `--debug` even in release mode.
bool debugLogPayloads = !kReleaseMode;

/// Builds and prints [message] only when payload logging is enabled.
///
/// Keep expensive work such as [logValue] inside the callback.
void debugLog(String Function() message) {
  if (debugLogPayloads) debugPrint(message());
}

/// Formats a message for logging, showing byte buffers as `<N bytes>`.
String logValue(Object? value) {
  final buffer = StringBuffer();
  _writeValue(buffer, value);
  return buffer.toString();
}

/// Writes nested values directly so logging doesn't copy the message tree.
void _writeValue(StringBuffer buffer, Object? value) {
  if (value is Uint8List) {
    buffer.write("<${value.length} bytes>");
  } else if (value is Map) {
    buffer.write("{");
    var first = true;
    value.forEach((key, item) {
      if (!first) buffer.write(", ");
      first = false;
      _writeValue(buffer, key);
      buffer.write(": ");
      _writeValue(buffer, item);
    });
    buffer.write("}");
  } else if (value is List) {
    buffer.write("[");
    for (var i = 0; i < value.length; i++) {
      if (i > 0) buffer.write(", ");
      _writeValue(buffer, value[i]);
    }
    buffer.write("]");
  } else {
    buffer.write(value);
  }
}
