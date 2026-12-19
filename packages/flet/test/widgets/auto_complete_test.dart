import 'package:flet/src/controls/auto_complete.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

/// Records the events controls send to Python.
class _RecordingBackend extends FletBackend {
  _RecordingBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);

  final events = <String>[];

  @override
  void triggerControlEvent(Control control, String eventName,
      [dynamic eventData]) {
    events.add(eventName);
  }
}

/// Shows an `AutoComplete` with [properties], followed by a plain text field,
/// and returns that field's focus node.
Future<FocusNode> _pumpAutoComplete(WidgetTester tester,
    _RecordingBackend backend, Map<String, dynamic> properties) async {
  final control = Control(
      id: 1,
      type: 'AutoComplete',
      properties: {
        'suggestions': [
          {'key': 'apple', 'value': 'Apple'},
          {'key': 'banana', 'value': 'Banana'},
        ],
        ...properties,
      },
      backend: backend);
  final next = FocusNode();
  addTearDown(next.dispose);
  await tester.pumpWidget(MaterialApp(
      home: Scaffold(
          body: Column(children: [
    AutoCompleteControl(control: control),
    TextField(focusNode: next),
  ]))));
  return next;
}

/// Types a prefix of a suggestion and performs [action].
Future<void> _typeAndAct(WidgetTester tester, TextInputAction action) async {
  await tester.enterText(find.byType(TextField).first, 'app');
  await tester.pumpAndSettle();
  await tester.testTextInput.receiveAction(action);
  await tester.pumpAndSettle();
}

void main() {
  late _RecordingBackend backend;
  setUp(() => backend = _RecordingBackend());

  group('AutoComplete.text_input_action', () {
    testWidgets('is passed to the input field', (tester) async {
      await _pumpAutoComplete(tester, backend, {'text_input_action': 'go'});

      expect(
          tester
              .widget<TextField>(find.byType(TextField).first)
              .textInputAction,
          TextInputAction.go);
    });

    testWidgets('NEXT selects the highlighted suggestion and moves focus',
        (tester) async {
      final next = await _pumpAutoComplete(
          tester, backend, {'text_input_action': 'next'});
      await _typeAndAct(tester, TextInputAction.next);

      expect(backend.events, contains('select'));
      expect(next.hasFocus, isTrue);
    });

    testWidgets('DONE selects the highlighted suggestion and removes focus',
        (tester) async {
      final next = await _pumpAutoComplete(
          tester, backend, {'text_input_action': 'done'});
      await _typeAndAct(tester, TextInputAction.done);

      expect(backend.events, contains('select'));
      expect(next.hasFocus, isFalse);
      expect(
          tester
              .widget<TextField>(find.byType(TextField).first)
              .focusNode!
              .hasFocus,
          isFalse);
    });
  });
}
