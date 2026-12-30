@TestOn('browser')
library;

import 'dart:async';
import 'dart:js_interop';
import 'dart:js_interop_unsafe';
import 'dart:typed_data';

import 'package:flet/src/services/file_storage_backend_web.dart';
import 'package:flutter_test/flutter_test.dart';

import 'file_storage_backend_contract.dart';

/// The OPFS backend in a real browser: `flutter test --platform chrome`.
void main() {
  fileStorageBackendContract(createFileStorageBackend);

  test("an unsuccessful first write never publishes the target", () async {
    final backend = createFileStorageBackend();
    final folder = ["flet", "publish-${DateTime.now().microsecondsSinceEpoch}"];
    final path = [...folder, "notes"];
    final constructor = globalContext["FileSystemFileHandle"] as JSObject;
    final prototype = constructor["prototype"] as JSObject;
    final move = prototype["move"];
    final publishing = Completer<void>();
    final finish = Completer<JSAny?>();
    prototype["move"] = ((JSObject folder, JSString name) {
      publishing.complete();
      return finish.future.toJS;
    }).toJS;
    try {
      final failure =
          expectLater(backend.write(path, Uint8List(1)), throwsA(anything));
      await publishing.future;
      expect(await backend.read(path), isNull);
      expect(await backend.list(folder), isEmpty);
      finish.completeError(StateError("publish failed"));
      await failure;
      expect(await backend.read(path), isNull);
      expect(await backend.list(folder), isEmpty);
    } finally {
      prototype["move"] = move;
    }
    await backend.write(path, Uint8List(1));
    expect(await backend.read(path), [0]);
    await backend.delete(path);
  });

  // Safari: move() needs the folder too, and writing a part of a buffer writes
  // all of it.
  test("a file is saved in a browser like Safari", () async {
    final backend = createFileStorageBackend();
    final path = ["flet", "safari-${DateTime.now().microsecondsSinceEpoch}"];
    final file = (globalContext["FileSystemFileHandle"]
        as JSObject)["prototype"] as JSObject;
    final stream = (globalContext["FileSystemWritableFileStream"]
        as JSObject)["prototype"] as JSObject;
    final move = file["move"], write = stream["write"];
    final patch = globalContext.callMethod<JSFunction>(
        "eval".toJS,
        """(file, stream, move, write) => {
          file.move = function (folder, name) {
            if (arguments.length < 2) throw new TypeError("Not enough arguments");
            return move.call(this, folder, name);
          };
          stream.write = function (data) {
            return write.call(this, ArrayBuffer.isView(data) ? data.buffer : data);
          };
        }"""
            .toJS);
    patch.callAsFunction(null, file, stream, move, write);
    try {
      final data =
          Uint8List.sublistView(Uint8List.fromList([9, 1, 2, 9]), 1, 3);
      await backend.write(path, data);
      expect(await backend.read(path), [1, 2]);
      await backend.write(path, data);
      expect(await backend.read(path), [1, 2]);
    } finally {
      file["move"] = move;
      stream["write"] = write;
      await backend.delete(path);
    }
  });

  test("reads and lists while another tab replaces the file", () async {
    final writer = createFileStorageBackend();
    final reader = createFileStorageBackend();
    final folder = ["flet", "replace-${DateTime.now().microsecondsSinceEpoch}"];
    final path = [...folder, "notes"];
    await writer.write(path, Uint8List(300000));
    var writing = true;
    Future<void> read() async {
      while (writing) {
        final data = await reader.read(path);
        expect(data, hasLength(300000));
        expect(data!.toSet(), hasLength(1), reason: "a mix of two writes");
      }
    }

    Future<void> list() async {
      while (writing) {
        // Chrome's own copy, `notes.crswap`, may be there until the write is done.
        expect(await reader.list(folder), containsPair("notes", 300000));
      }
    }

    Future<void> write() async {
      try {
        for (var i = 0; i < 400; i++) {
          final data = Uint8List(300000)..fillRange(0, 300000, i % 256);
          await writer.write(path, data);
        }
      } finally {
        writing = false;
      }
    }

    await Future.wait([write(), read(), read(), list()]);
    await writer.delete(path);
    expect(await reader.read(path), isNull);
  });

  test("a file that can't be read is an error", () async {
    final backend = createFileStorageBackend();
    final path = ["flet", "read-${DateTime.now().microsecondsSinceEpoch}", "a"];
    await backend.write(path, Uint8List(1));
    final constructor = globalContext["FileSystemFileHandle"] as JSObject;
    final prototype = constructor["prototype"] as JSObject;
    final getFile = prototype["getFile"];
    final error = (globalContext["DOMException"] as JSFunction)
        .callAsConstructor<JSObject>("no".toJS, "NotReadableError".toJS);
    var calls = 0;
    prototype["getFile"] = (() {
      calls++;
      return globalContext
          .getProperty<JSObject>("Promise".toJS)
          .callMethod<JSObject>("reject".toJS, error);
    }).toJS;
    try {
      await expectLater(backend.read(path), throwsA(anything));
      expect(calls, greaterThan(1));
    } finally {
      prototype["getFile"] = getFile;
    }
    expect(await backend.read(path), [0]);
    await backend.delete(path);
  });
}
