import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// A backend that applies control updates locally and records the events and
/// property updates that would be sent to Python.
class _RecordingBackend extends FletBackend {
  _RecordingBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final events = <String>[];
  final pythonUpdates = <Map<String, dynamic>>[];

  @override
  void updateControl(int id, Map<String, dynamic> props,
      {bool dart = true, bool python = true, bool notify = false}) {
    final control = controlsIndex.get(id);
    if (control == null) return;
    if (dart) control.update(props, shouldNotify: notify);
    if (python) pythonUpdates.add(props);
  }

  @override
  void triggerControlEventById(int controlId, String eventName,
      [dynamic eventData]) {
    events.add(eventName);
  }
}

/// A dialog control type, the properties it needs to show something, and a
/// finder for what it shows.
typedef _DialogType = ({
  String type,
  Map<String, dynamic> props,
  Finder shown,
});

final _dialogTypes = <_DialogType>[
  (
    type: 'AlertDialog',
    props: {
      'title': {'_c': 'Text', '_i': 3, 'value': 'Dialog title'},
    },
    shown: find.text('Dialog title', skipOffstage: false),
  ),
  (
    type: 'CupertinoAlertDialog',
    props: {
      'title': {'_c': 'Text', '_i': 3, 'value': 'Dialog title'},
    },
    shown: find.text('Dialog title', skipOffstage: false),
  ),
  (
    type: 'BottomSheet',
    props: {
      'content': {'_c': 'Text', '_i': 3, 'value': 'Sheet content'},
    },
    shown: find.text('Sheet content', skipOffstage: false),
  ),
  (
    type: 'CupertinoBottomSheet',
    props: {
      'content': {'_c': 'Text', '_i': 3, 'value': 'Sheet content'},
    },
    shown: find.text('Sheet content', skipOffstage: false),
  ),
  (
    type: 'DatePicker',
    props: {},
    shown: find.byType(DatePickerDialog, skipOffstage: false),
  ),
  (
    type: 'TimePicker',
    props: {},
    shown: find.byType(TimePickerDialog, skipOffstage: false),
  ),
  (
    type: 'DateRangePicker',
    props: {},
    shown: find.byType(DateRangePickerDialog, skipOffstage: false),
  ),
];

/// How many views the test [Navigator] has, and whether the dialog control is
/// mounted in the top one, as a Flet `View` mounts the page's dialogs.
typedef _Host = ({int views, bool dialogs});

/// Pumps the dialog control (id 2) of [dialogType] in the top view of a
/// Flet-like [Navigator] that the returned host notifier describes.
///
/// Each build mounts the control the backend has under id 2, so a control
/// that replaces it, as one Python re-adds does, is the one mounted.
Future<({_RecordingBackend backend, Control dialog, ValueNotifier<_Host> host})>
    _pumpDialog(WidgetTester tester, _DialogType dialogType,
        {bool open = true}) async {
  tester.view.devicePixelRatio = 1.0;
  tester.view.physicalSize = const Size(800, 1000);
  addTearDown(tester.view.reset);

  final backend = _RecordingBackend();
  final dialog = Control.fromMap({
    '_c': dialogType.type,
    '_i': 2,
    'open': open,
    'on_dismiss': true,
    ...dialogType.props,
  }, backend);
  final host = ValueNotifier<_Host>((views: 1, dialogs: true));
  addTearDown(host.dispose);

  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
    value: backend,
    child: MaterialApp(
      home: ValueListenableBuilder<_Host>(
        valueListenable: host,
        builder: (context, h, _) => Navigator(
          pages: [
            for (var view = 1; view <= h.views; view++)
              MaterialPage(
                key: ValueKey('view$view'),
                child: Scaffold(
                  body: Stack(children: [
                    Center(child: Text('View $view content')),
                    if (view == h.views && h.dialogs)
                      ControlWidget(
                          key: const ValueKey(2),
                          control: backend.controlsIndex.get(2)!),
                  ]),
                ),
              ),
          ],
          onDidRemovePage: (_) {},
        ),
      ),
    ),
  ));
  await tester.pumpAndSettle();
  return (backend: backend, dialog: dialog, host: host);
}

/// Applies a property change the way a patch from Python does.
Future<void> _patch(
    WidgetTester tester, Control control, Map<String, dynamic> props) async {
  control.update(props, shouldNotify: true);
  await tester.pumpAndSettle();
}

void main() {
  for (final dialogType in _dialogTypes) {
    group(dialogType.type, () {
      testWidgets('opens, and closes on open=false with one dismiss',
          (tester) async {
        final r = await _pumpDialog(tester, dialogType, open: false);
        expect(dialogType.shown, findsNothing);

        await _patch(tester, r.dialog, {'open': true});
        expect(tester.takeException(), isNull);
        expect(dialogType.shown, findsOneWidget);

        await _patch(tester, r.dialog, {'open': false});
        expect(tester.takeException(), isNull);
        expect(dialogType.shown, findsNothing);
        expect(r.backend.events.where((e) => e == 'dismiss'), hasLength(1));
        expect(r.dialog.get<bool>('open'), isFalse);
      });

      testWidgets(
          'removed while open removes its popup without a dismiss, and shows '
          'it again when mounted again', (tester) async {
        final r = await _pumpDialog(tester, dialogType);
        expect(dialogType.shown, findsOneWidget);

        // The control leaves the page while open, as when it is hidden.
        r.host.value = (views: 1, dialogs: false);
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(dialogType.shown, findsNothing);
        expect(r.backend.events, isEmpty);
        expect(r.backend.pythonUpdates, isEmpty);
        expect(r.dialog.get<bool>('open'), isTrue);

        // It is still open, so mounting it again shows it again.
        r.host.value = (views: 1, dialogs: true);
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(dialogType.shown, findsOneWidget);

        // And it still closes, with one dismiss.
        await _patch(tester, r.dialog, {'open': false});
        expect(dialogType.shown, findsNothing);
        expect(r.backend.events.where((e) => e == 'dismiss'), hasLength(1));
      });

      testWidgets('moves to a view pushed while it is open', (tester) async {
        final r = await _pumpDialog(tester, dialogType);

        // The page's dialogs move to the new top view.
        r.host.value = (views: 2, dialogs: true);
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(find.text('View 2 content'), findsOneWidget);
        // One popup, above the new view; none left below it.
        expect(dialogType.shown, findsOneWidget);
        expect(r.backend.events, isEmpty);

        await _patch(tester, r.dialog, {'open': false});
        expect(dialogType.shown, findsNothing);
        expect(r.backend.events.where((e) => e == 'dismiss'), hasLength(1));
      });

      testWidgets(
          'moves to a view pushed while open, as a new control with the same '
          'id', (tester) async {
        final r = await _pumpDialog(tester, dialogType);

        // Python re-adds the open dialog as a new control with the same id.
        final replacement = Control.fromMap({
          '_c': dialogType.type,
          '_i': 2,
          'open': true,
          'on_dismiss': true,
          ...dialogType.props,
        }, r.backend);

        r.host.value = (views: 2, dialogs: true);
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        // One popup: removing the old one doesn't reset the new control.
        expect(dialogType.shown, findsOneWidget);
        expect(r.backend.events, isEmpty);

        await _patch(tester, replacement, {'open': false});
        expect(dialogType.shown, findsNothing);
        expect(r.backend.events.where((e) => e == 'dismiss'), hasLength(1));
      });

      testWidgets(
          'moves back to the previous view when the view it moved to is '
          'popped', (tester) async {
        final r = await _pumpDialog(tester, dialogType);
        r.host.value = (views: 2, dialogs: true);
        await tester.pumpAndSettle();
        expect(dialogType.shown, findsOneWidget);

        // The top view is popped while the dialog is still open, and the
        // page's dialogs move back to view 1.
        r.host.value = (views: 1, dialogs: true);
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(find.text('View 1 content'), findsOneWidget);
        expect(dialogType.shown, findsOneWidget);
        expect(r.backend.events, isEmpty);
        expect(r.backend.pythonUpdates, isEmpty);
        expect(r.dialog.get<bool>('open'), isTrue);

        await _patch(tester, r.dialog, {'open': false});
        expect(dialogType.shown, findsNothing);
        expect(r.backend.events.where((e) => e == 'dismiss'), hasLength(1));
      });

      testWidgets(
          'replaced in the same view while open, as a new control with the '
          'same id, shows one popup', (tester) async {
        final r = await _pumpDialog(tester, dialogType);

        // Python removes the open dialog and adds it again before Flutter
        // builds another frame, so the same state builds the new control.
        final replacement = Control.fromMap({
          '_c': dialogType.type,
          '_i': 2,
          'open': true,
          'on_dismiss': true,
          ...dialogType.props,
        }, r.backend);
        tester
            .element(find.byType(ValueListenableBuilder<_Host>))
            .markNeedsBuild();
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(dialogType.shown, findsOneWidget);
        expect(r.backend.events, isEmpty);

        await _patch(tester, replacement, {'open': false});
        expect(dialogType.shown, findsNothing);
        expect(r.backend.events.where((e) => e == 'dismiss'), hasLength(1));
      });

      testWidgets('reopened while its popup is closing stays open',
          (tester) async {
        final r = await _pumpDialog(tester, dialogType);

        r.dialog.update({'open': false}, shouldNotify: true);
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 20));
        r.dialog.update({'open': true}, shouldNotify: true);
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(dialogType.shown, findsOneWidget);
        expect(r.dialog.get<bool>('open'), isTrue);
        expect(r.dialog.get<bool>('_open'), isTrue);

        await _patch(tester, r.dialog, {'open': false});
        expect(dialogType.shown, findsNothing);
        expect(r.dialog.get<bool>('open'), isFalse);
      });
    });
  }

  final pickerValues = <String, Map<String, dynamic>>{
    'DatePicker': {'value': DateTime.utc(2026, 1, 15)},
    'TimePicker': {'value': const TimeOfDay(hour: 9, minute: 30)},
    'DateRangePicker': {
      'start_value': DateTime.utc(2026, 1, 15),
      'end_value': DateTime.utc(2026, 1, 20),
    },
  };
  for (final MapEntry(key: type, value: values) in pickerValues.entries) {
    testWidgets('$type keeps a value set in the update that closes it',
        (tester) async {
      final dialogType = _dialogTypes.firstWhere((t) => t.type == type);
      final r = await _pumpDialog(tester, dialogType);

      await _patch(tester, r.dialog, {...values, 'open': false});

      expect(tester.takeException(), isNull);
      expect(dialogType.shown, findsNothing);
      for (final MapEntry(:key, :value) in values.entries) {
        expect(r.dialog.get(key), value, reason: key);
        expect(
            r.backend.pythonUpdates.where((u) => u.containsKey(key)), isEmpty,
            reason: key);
      }
      expect(r.backend.events, ['dismiss']);
    });
  }
}
