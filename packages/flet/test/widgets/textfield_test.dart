import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// Records the property updates and events controls send to Python.
class _EventBackend extends FletBackend {
  _EventBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final updates = <Map<String, dynamic>>[];
  final events = <String>[];

  @override
  void updateControl(int id, Map<String, dynamic> props,
      {bool dart = true, bool python = true, bool notify = false}) {
    if (python) updates.add(Map.of(props));
    super.updateControl(id, props, dart: dart, python: false, notify: notify);
  }

  @override
  void triggerControlEvent(Control control, String eventName, [dynamic data]) {
    events.add(eventName);
  }
}

/// Shows a text field of type [type], focuses it and returns
/// the backend that records its events.
Future<_EventBackend> _pumpField(WidgetTester tester, String type,
    {Map<String, dynamic> properties = const {}}) async {
  final backend = _EventBackend();
  final field = Control.fromMap({
    '_c': type,
    '_i': 1,
    'shift_enter': true,
    'on_submit': true,
    ...properties,
  }, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
          home: Scaffold(body: Center(child: ControlWidget(control: field))))));
  await tester.showKeyboard(find.byType(EditableText));
  return backend;
}

void main() {
  for (final type in ['TextField', 'CupertinoTextField']) {
    group('$type with shift_enter', () {
      testWidgets('Enter submits when no IME is composing', (tester) async {
        final backend = await _pumpField(tester, type);
        tester.testTextInput.updateEditingValue(const TextEditingValue(
            text: 'hello', selection: TextSelection.collapsed(offset: 5)));
        await tester.pump();

        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        expect(backend.events.where((e) => e == 'submit'), hasLength(1));
      });

      testWidgets('Enter does not submit while an IME is composing',
          (tester) async {
        final backend = await _pumpField(tester, type);
        tester.testTextInput.updateEditingValue(const TextEditingValue(
            text: 'nihao',
            selection: TextSelection.collapsed(offset: 5),
            composing: TextRange(start: 0, end: 5)));
        await tester.pump();

        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        expect(backend.events, isNot(contains('submit')));

        // The IME can commit by collapsing the range at the cursor.
        tester.testTextInput.updateEditingValue(const TextEditingValue(
            text: 'nihao',
            selection: TextSelection.collapsed(offset: 5),
            composing: TextRange.collapsed(5)));
        await tester.pump();
        await tester.sendKeyEvent(LogicalKeyboardKey.enter);
        expect(backend.events.where((e) => e == 'submit'), hasLength(1));
      });

      testWidgets('Up and Down reach the IME during candidate selection',
          (tester) async {
        await _pumpField(tester, type,
            properties: {'ignore_up_down_keys': true});
        const value = TextEditingValue(
            text: 'hi nihao',
            selection: TextSelection.collapsed(offset: 6),
            composing: TextRange(start: 3, end: 8));
        tester.testTextInput.updateEditingValue(value);
        await tester.pump();

        final controller =
            tester.widget<EditableText>(find.byType(EditableText)).controller;
        for (final key in [
          LogicalKeyboardKey.arrowUp,
          LogicalKeyboardKey.arrowDown
        ]) {
          expect(await tester.sendKeyDownEvent(key), isFalse);
          await tester.sendKeyUpEvent(key);
          expect(controller.value, value);
        }
      }, variant: TargetPlatformVariant.only(TargetPlatform.linux));
    });
  }

  for (final type in ['TextField', 'CupertinoTextField']) {
    group('$type.clear()', () {
      testWidgets('clears a hidden field before it is shown', (tester) async {
        final backend = _EventBackend();
        final row = Control.fromMap({
          '_c': 'Row',
          '_i': 1,
          'controls': [
            {
              '_c': type,
              '_i': 2,
              'visible': false,
              'value': 'hello',
              'on_change': true,
            }
          ],
        }, backend);
        await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
            value: backend,
            child: MaterialApp(
                home: Scaffold(body: ControlWidget(control: row)))));
        final field = row.children('controls', visibleOnly: false).single;
        expect(find.byType(EditableText), findsNothing);
        expect(field.hasInvokeMethodListeners, isFalse);

        final cleared = field.invokeMethod('clear', null, Duration.zero);
        await tester.pump();
        await cleared;
        expect(field.get<String>('value'), '');
        expect(backend.updates, [
          {'value': ''}
        ]);

        field.updateProperties({'visible': true}, python: false, notify: true);
        await tester.pump();
        expect(
            tester
                .widget<EditableText>(find.byType(EditableText))
                .controller
                .text,
            isEmpty);
        expect(backend.events, isNot(contains('change')));
      });

      testWidgets('empties typed text and reports an empty value',
          (tester) async {
        final backend =
            await _pumpField(tester, type, properties: {'on_change': true});
        final field = backend.controlsIndex.get(1)!;
        await tester.enterText(find.byType(EditableText), 'hello');
        await tester.pump();
        backend.updates.clear();
        backend.events.clear();

        await field.invokeMethod('clear', null, const Duration(seconds: 1));
        await tester.pump();

        expect(
            tester
                .widget<EditableText>(find.byType(EditableText))
                .controller
                .text,
            isEmpty);
        expect(backend.updates, [
          {'value': ''}
        ]);
        expect(backend.events, isNot(contains('change')));
      });
    });
  }

  testWidgets('Material TextField requests a clipboard image while composing',
      (tester) async {
    final messenger = tester.binding.defaultBinaryMessenger;
    const channel = MethodChannel('pasteboard');
    final calls = <String>[];
    messenger.setMockMethodCallHandler(channel, (call) async {
      calls.add(call.method);
      return null;
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));

    await _pumpField(tester, 'TextField',
        properties: {'shift_enter': false, 'on_paste_files': true});
    tester.testTextInput.updateEditingValue(const TextEditingValue(
        text: 'nihao',
        selection: TextSelection.collapsed(offset: 5),
        composing: TextRange(start: 0, end: 5)));
    await tester.pump();

    await tester.sendKeyDownEvent(LogicalKeyboardKey.controlLeft);
    await tester.sendKeyEvent(LogicalKeyboardKey.keyV);
    await tester.sendKeyUpEvent(LogicalKeyboardKey.controlLeft);
    expect(calls, ['image']);
  }, skip: kIsWeb, variant: TargetPlatformVariant.only(TargetPlatform.linux));
}
