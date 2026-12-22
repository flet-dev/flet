import 'package:file_picker/file_picker.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/models/control.dart';
import 'package:flet/src/services/clipboard.dart';
import 'package:flet/src/services/file_picker.dart';
import 'package:flet/src/utils/log_value.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// Captures the bytes passed to the platform without opening a file dialog.
class _FilePicker extends FilePickerPlatform {
  late Uint8List saved;

  @override
  Future<Uri?> saveFile({
    required String fileName,
    required Uint8List bytes,
    required String mimeType,
    String? dialogTitle,
    String? initialDirectory,
    List<String>? allowedExtensions,
    Function(FilePickerStatus)? onFileSaving,
    DarwinOptions darwinOptions = const DarwinOptions(),
    WindowsOptions windowsOptions = const WindowsOptions(),
    LinuxOptions linuxOptions = const LinuxOptions(),
    WebOptions webOptions = const WebOptions(),
  }) async {
    saved = bytes;
    return null;
  }
}

/// Fails if logging tries to format a disabled payload.
class _Unprintable {
  @override
  String toString() => throw StateError('Unexpected payload formatting');
}

/// Checks payload formatting and the logs produced while processing messages.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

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
    expect(logValue([{}, [], true, null]), "[{}, [], true, null]");
  });

  group('payload logs', () {
    late FletBackend backend;
    final lines = <String>[];
    final bytes = Uint8List.fromList([93, 42, 17]);

    setUp(() {
      final originalLogging = debugLogPayloads;
      addTearDown(() => debugLogPayloads = originalLogging);
      backend = FletBackend(
          pageUri: Uri.parse('mock'),
          assetsDir: '',
          extensions: [],
          multiView: false)
        ..isLoading = false;
      addTearDown(backend.dispose);
      lines.clear();
      final original = debugPrint;
      debugPrint = (String? message, {int? wrapWidth}) {
        if (message != null) lines.add(message);
      };
      addTearDown(() => debugPrint = original);
    });

    test('debugLog builds its message once and only when enabled', () {
      var builds = 0;
      debugLogPayloads = false;
      debugLog(() => 'disabled ${++builds}');
      debugLogPayloads = true;
      debugLog(() => 'enabled ${++builds}');

      expect(builds, 1);
      expect(lines, ['enabled 1']);
    });

    test('disabling payload logs skips formatting and still delivers arguments',
        () async {
      final control =
          Control(id: 2, type: 'Test', properties: {}, backend: backend);
      control.addInvokeMethodListener((name, args) async => args);
      final args = {'data': _Unprintable()};
      debugLogPayloads = false;
      expect(
          await control.invokeMethod('send', args, const Duration(seconds: 1)),
          same(args));
      expect(lines, isEmpty);
    });

    test('clipboard image logging follows the payload switch', () async {
      final messenger =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      const channel = MethodChannel('pasteboard');
      messenger.setMockMethodCallHandler(channel, (call) async {
        expect(call.method, 'writeImage');
        return null;
      });
      addTearDown(() => messenger.setMockMethodCallHandler(channel, null));
      final control =
          Control(id: 2, type: 'Clipboard', properties: {}, backend: backend);
      final service = ClipboardService(control: control)..init();
      addTearDown(service.dispose);
      lines.clear();
      for (final enabled in [false, true]) {
        debugLogPayloads = enabled;
        await control.invokeMethod(
            'set_image', {'data': bytes}, const Duration(seconds: 1));
        if (!enabled) expect(lines, isEmpty);
      }
      expect(lines, ['Clipboard(2).set_image({data: <3 bytes>})']);
    }, skip: kIsWeb);

    test('image patches keep the original bytes', () {
      final image =
          Control(id: 2, type: 'Image', properties: {}, backend: backend);
      image.applyPatch([
        [0],
        [0, 0, 'src', bytes],
      ], backend);

      expect(image.get('src'), same(bytes));
      expect(lines, contains(contains('src, <3 bytes>')));
    });

    test('both event dispatch and send summarize a stream chunk', () {
      final recorder = Control(
          id: 2,
          type: 'AudioRecorder',
          properties: {'on_stream': true},
          backend: backend);
      recorder.triggerEvent('stream', {'chunk': bytes});

      expect(lines.where((line) => line.contains('chunk: <3 bytes>')),
          hasLength(2));
    });

    test('method dispatch logs FilePicker arguments once', () async {
      final original = FilePickerPlatform.instance;
      final picker = _FilePicker();
      FilePickerPlatform.instance = picker;
      addTearDown(() => FilePickerPlatform.instance = original);
      final control =
          Control(id: 2, type: 'FilePicker', properties: {}, backend: backend);
      final service = FilePickerService(control: control)..init();
      addTearDown(service.dispose);
      lines.clear();
      await control.invokeMethod(
          'save_file',
          {'file_name': 'test.bin', 'src_bytes': bytes},
          const Duration(seconds: 1));

      expect(picker.saved, bytes);
      expect(lines, [
        'FilePicker(2).save_file({file_name: test.bin, src_bytes: <3 bytes>})',
      ]);
    });
  });
}
