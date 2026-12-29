import 'dart:async';
import 'dart:js_interop';
import 'dart:js_interop_unsafe';
import 'dart:typed_data';

import 'package:web/web.dart' as web;

import 'file_storage_space.dart';
import 'storage_lock_web.dart';

/// `ft.FileStorage` on web: the origin private file system (OPFS), used from
/// the page, where the app's own Python can't reach it.
///
/// New files are published by moving a completed staging file. Replacements
/// commit on `close()`. Web Locks coordinate clients across tabs.
FileStorageBackend createFileStorageBackend() => _OpfsBackend();

class _OpfsBackend implements FileStorageBackend {
  /// Held locks: completing one releases it.
  final Map<String, Completer<JSAny?>> _locks = {};

  /// Locks released but not yet free: Web Locks lets go of a lock some time
  /// after the promise holding it settles. Completes when it's free.
  final Map<String, Future<void>> _releasing = {};

  Future<web.FileSystemDirectoryHandle> _root() async {
    var navigator = web.window.navigator as JSObject;
    var storage = navigator["storage"] as JSObject?;
    if (storage == null || !storage.has("getDirectory")) {
      throw UnsupportedError(
          "FileStorage needs the browser's origin private file system, which "
          "this page doesn't have.");
    }
    return (storage as web.StorageManager).getDirectory().toDart;
  }

  /// The folder at [segments], or `null` if it doesn't exist and [create]
  /// is false.
  Future<web.FileSystemDirectoryHandle?> _dir(List<String> segments,
      {bool create = false}) async {
    var dir = await _root();
    for (var s in segments) {
      try {
        dir = await dir
            .getDirectoryHandle(
                s, web.FileSystemGetDirectoryOptions(create: create))
            .toDart;
      } catch (e) {
        if (!create && _isNotFound(e)) return null;
        rethrow;
      }
    }
    return dir;
  }

  Future<web.FileSystemFileHandle?> _file(
      web.FileSystemDirectoryHandle? dir, String name) async {
    if (dir == null) return null;
    try {
      return await dir.getFileHandle(name).toDart;
    } catch (e) {
      if (_isNotFound(e)) return null;
      rethrow;
    }
  }

  @override
  Future<T> mutate<T>(String folder, Future<T> Function() action) =>
      withStorageLock("flet.file_storage.mutate/$folder", action);

  @override
  Future<Uint8List?> read(List<String> path) async {
    final dir = await _dir(path.sublist(0, path.length - 1));
    return _withFile(dir, path.last,
        (file) async => (await file.arrayBuffer().toDart).toDart.asUint8List());
  }

  /// [use] of the file [name] of [dir], or `null` if it doesn't exist.
  ///
  /// A `File` is of the contents it was opened with: when a write replaces them
  /// before [use] is done, or while it's being opened, the browser fails with
  /// `NotReadableError` or `NotFoundError`. The file is then opened again.
  Future<T?> _withFile<T>(web.FileSystemDirectoryHandle? dir, String name,
      Future<T> Function(web.File file) use) async {
    for (var tries = 1;; tries++) {
      final handle = await _file(dir, name);
      if (handle == null) return null;
      try {
        return await use(await handle.getFile().toDart);
      } catch (e) {
        final replaced =
            _isNotFound(e) || _isDomException(e, "NotReadableError");
        if (!replaced || tries == _maxReadTries) rethrow;
      }
      await Future<void>.delayed(Duration(milliseconds: 5 * tries));
    }
  }

  static const _maxReadTries = 10;

  @override
  Future<void> write(List<String> path, Uint8List data) async {
    var dir = await _dir(path.sublist(0, path.length - 1), create: true);
    final existing = await _file(dir, path.last);
    if (existing != null) {
      await _writeContents(existing, data);
      return;
    }
    // The folder's mutation lock gives us exclusive use of the staging name.
    // A crashed writer can leave it behind. The next write reuses it.
    final staging = await dir!
        .getFileHandle(
            fileStorageTempSuffix, web.FileSystemGetFileOptions(create: true))
        .toDart;
    try {
      if (!(staging as JSObject).has("move")) {
        throw UnsupportedError(
            "Atomic FileStorage creation needs OPFS file moves.");
      }
      await _writeContents(staging, data);
      // With its folder: Safari has no move() with only a name.
      await (staging as JSObject)
          .callMethod<JSPromise<JSAny?>>("move".toJS, dir, path.last.toJS)
          .toDart;
    } catch (_) {
      await dir.removeEntry(fileStorageTempSuffix).toDart;
      rethrow;
    }
  }

  Future<void> _writeContents(
      web.FileSystemFileHandle handle, Uint8List data) async {
    if (!(handle as JSObject).has("createWritable")) {
      throw UnsupportedError("FileStorage needs writable OPFS files.");
    }
    var stream = await handle.createWritable().toDart;
    try {
      // As a Blob: given a part of a buffer, Safari writes all of the buffer.
      await stream.write(web.Blob([data.toJS].toJS)).toDart;
      await stream.close().toDart;
    } catch (e) {
      // Drop the half-written swap file; the old contents stay.
      await stream.abort().toDart.catchError((_) => null);
      rethrow;
    }
  }

  @override
  Future<bool> delete(List<String> path) async {
    var dir = await _dir(path.sublist(0, path.length - 1));
    if (dir == null) return false;
    try {
      await dir.removeEntry(path.last).toDart;
      return true;
    } catch (e) {
      if (_isNotFound(e)) return false;
      rethrow;
    }
  }

  @override
  Future<Map<String, int>> list(List<String> folder) async {
    var out = <String, int>{};
    var dir = await _dir(folder);
    if (dir != null) await _walk(dir, "", out);
    return out;
  }

  Future<void> _walk(web.FileSystemDirectoryHandle dir, String prefix,
      Map<String, int> out) async {
    // FileSystemDirectoryHandle is an async iterable; package:web doesn't
    // bind values(), so step its iterator by hand.
    var iterator = (dir as JSObject).callMethod<JSObject>("values".toJS);
    while (true) {
      var step =
          await iterator.callMethod<JSPromise<JSObject>>("next".toJS).toDart;
      if ((step["done"] as JSBoolean?)?.toDart ?? true) break;
      var handle = step["value"] as web.FileSystemHandle;
      if (handle.name == fileStorageTempSuffix) continue;
      var name = "$prefix${handle.name}";
      if (handle.kind == "directory") {
        await _walk(handle as web.FileSystemDirectoryHandle, "$name/", out);
      } else {
        final size = await _withFile(dir, handle.name, (f) async => f.size);
        if (size != null) out[name] = size;
      }
    }
  }

  @override
  Future<bool> lock(String name, Duration timeout) async {
    var locks = (web.window.navigator as JSObject)["locks"] as JSObject?;
    if (locks == null) {
      throw UnsupportedError("FileStorage locks need the Web Locks API.");
    }
    // This page just released it: wait until it's actually free, so an
    // unlock followed by a lock behaves as it does natively.
    await _releasing[name];
    var granted = Completer<bool>();
    var release = Completer<JSAny?>();
    JSPromise<JSAny?> onGranted(JSAny? lock) {
      if (lock == null) {
        // ifAvailable and someone else holds it.
        if (!granted.isCompleted) granted.complete(false);
        return Future<JSAny?>.value(null).toJS;
      }
      if (!granted.isCompleted) granted.complete(true);
      return release.future.toJS;
    }

    var options = timeout == Duration.zero
        ? web.LockOptions(ifAvailable: true)
        : web.LockOptions(
            signal: web.AbortSignal.timeout(timeout.inMilliseconds));
    // Settles once the lock is released (or the request is aborted).
    var done = (locks as web.LockManager)
        .request(name, options, onGranted.toJS)
        .toDart
        .then((_) {}, onError: (_) {
      // Aborted by the timeout before it was granted.
      if (!granted.isCompleted) granted.complete(false);
    });
    var ok = await granted.future;
    if (ok) {
      _locks[name] = release;
      _held[name] = done;
    }
    return ok;
  }

  /// For each held lock, when its request settles: after it's released.
  final Map<String, Future<void>> _held = {};

  @override
  void unlock(String name) {
    var release = _locks.remove(name);
    if (release == null) return;
    var done = _held.remove(name)!;
    _releasing[name] = done;
    done.whenComplete(() {
      if (identical(_releasing[name], done)) _releasing.remove(name);
    });
    release.complete(null);
  }

  /// Whether [e] is the DOMException OPFS throws for a missing entry.
  static bool _isNotFound(Object e) => _isDomException(e, "NotFoundError");

  /// Whether [e] is the DOMException called [name].
  static bool _isDomException(Object e, String name) {
    try {
      if ((e as JSObject)["name"].dartify() == name) return true;
    } catch (_) {
      // Not a JS error object.
    }
    return e.toString().contains(name);
  }
}
