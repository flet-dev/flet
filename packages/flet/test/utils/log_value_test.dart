import 'dart:typed_data';

import 'package:flet/src/utils/log_value.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('byte buffers are shown as their length', () {
    final args = {
      "name": "db.sqlite",
      "data": Uint8List(16 * 1024 * 1024),
      "parts": [Uint8List(3), 1, "x"],
    };
    expect(logValue(args),
        "{name: db.sqlite, data: <16777216 bytes>, parts: [<3 bytes>, 1, x]}");
  });

  test('other values are as toString() shows them', () {
    expect(logValue(null), "null");
    expect(logValue([1, 2, 3]), "[1, 2, 3]");
    expect(logValue({"a": 1}), "{a: 1}");
  });
}
