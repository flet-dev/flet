import 'package:flet/src/controls/date_picker.dart';
import 'package:flet/src/controls/date_range_picker.dart';
import 'package:flet/src/controls/time_picker.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

/// Applies property updates to the picker and records what Python would get.
class _PickerBackend extends FletBackend {
  _PickerBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);

  late Control picker;
  final sent = <Map<String, dynamic>>[];
  final events = <String>[];

  @override
  void updateControl(int id, Map<String, dynamic> props,
      {bool dart = true, bool python = true, bool notify = false}) {
    if (dart) picker.update(props, shouldNotify: notify);
    if (python) sent.add(props);
  }

  @override
  void triggerControlEvent(Control control, String eventName, [dynamic data]) {
    events.add(eventName);
  }
}

void main() {
  final pickers = <String, (Widget Function(Control), Type)>{
    'DatePicker': (
      (control) => DatePickerControl(control: control),
      DatePickerDialog
    ),
    'TimePicker': (
      (control) => TimePickerControl(control: control),
      TimePickerDialog
    ),
    'DateRangePicker': (
      (control) => DateRangePickerControl(control: control),
      DateRangePickerDialog
    ),
  };

  for (final MapEntry(key: type, value: (build, dialogType))
      in pickers.entries) {
    testWidgets('$type closes its dialog when Python sets open to false',
        (tester) async {
      final backend = _PickerBackend();
      final control = Control(
          id: 1,
          type: type,
          properties: {'open': true, 'on_change': true, 'on_dismiss': true},
          backend: backend);
      backend.picker = control;

      Future<void> render() => tester.pumpWidget(MaterialApp(
          home: Scaffold(body: Builder(builder: (_) => build(control)))));

      await render();
      await tester.pumpAndSettle();
      expect(find.byType(dialogType), findsOneWidget);

      control.update({'open': false});
      await render();
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.byType(dialogType), findsNothing);
      expect(backend.events, ['dismiss']);
      expect(backend.sent.last['open'], isFalse);
    });

    testWidgets('$type reopened while closing keeps its new dialog',
        (tester) async {
      final backend = _PickerBackend();
      final control = Control(
          id: 1,
          type: type,
          properties: {'open': true, 'on_change': true, 'on_dismiss': true},
          backend: backend);
      backend.picker = control;

      Future<void> render() => tester.pumpWidget(MaterialApp(
          home: Scaffold(body: Builder(builder: (_) => build(control)))));

      await render();
      await tester.pumpAndSettle();
      control.update({'open': false});
      await render();
      await tester.pump(const Duration(milliseconds: 10));
      control.update({'open': true});
      await render();
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.byType(dialogType), findsOneWidget);
      expect(control.get('open'), isTrue);
      expect(backend.events, isEmpty);
      expect(backend.sent, isEmpty);
    });
  }
}
