import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// A backend that applies control updates locally and records the events
/// that would be sent to Python, with their data.
class _RecordingBackend extends FletBackend {
  _RecordingBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final events = <String>[];

  @override
  void updateControl(int id, Map<String, dynamic> props,
      {bool dart = true, bool python = true, bool notify = false}) {
    final control = controlsIndex.get(id);
    if (control == null) return;
    if (dart) control.update(props, shouldNotify: notify);
  }

  @override
  void triggerControlEventById(int controlId, String eventName,
      [dynamic eventData]) {
    events.add('$eventName $eventData');
  }

  @override
  void triggerControlEvent(Control control, String eventName,
      [dynamic eventData]) {
    events.add('$eventName $eventData');
  }

  /// The `view_pop` events sent so far.
  List<String> get viewPops =>
      events.where((e) => e.startsWith('view_pop')).toList();
}

/// Shows a `Page` with the Views `/` and `/two`, and an `AlertDialog` that is
/// open over `/two` when [dialogOpen] is `true`.
Future<_RecordingBackend> _pumpPage(WidgetTester tester,
    {required bool dialogOpen}) async {
  final backend = _RecordingBackend()..pageSize = const Size(800, 600);
  final page = Control.fromMap({
    '_c': 'Page',
    '_i': 1,
    'views': [
      {
        '_c': 'View',
        '_i': 10,
        'route': '/',
        'controls': [
          {'_c': 'Text', '_i': 11, 'value': 'view one'}
        ]
      },
      {
        '_c': 'View',
        '_i': 20,
        'route': '/two',
        'controls': [
          {'_c': 'Text', '_i': 21, 'value': 'view two'}
        ]
      },
    ],
    '_overlay': {'_c': 'Overlay', '_i': 30, 'controls': []},
    '_dialogs': {
      '_c': 'Dialogs',
      '_i': 40,
      'controls': [
        {
          '_c': 'AlertDialog',
          '_i': 41,
          'open': dialogOpen,
          'on_dismiss': true,
          'title': {'_c': 'Text', '_i': 42, 'value': 'the dialog'},
        }
      ]
    },
  }, backend);

  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend, child: ControlWidget(control: page)));
  await tester.pumpAndSettle();
  return backend;
}

/// Sends one system Back, as the Android back button does, and settles.
Future<void> _back(WidgetTester tester) async {
  await tester.binding.handlePopRoute();
  await tester.pumpAndSettle();
}

void main() {
  group('Page system Back', () {
    testWidgets('closes only the dialog open over the top View',
        (tester) async {
      final backend = await _pumpPage(tester, dialogOpen: true);
      expect(find.text('view two'), findsOneWidget);
      expect(find.text('the dialog'), findsOneWidget);

      await _back(tester);
      expect(find.text('the dialog'), findsNothing);
      expect(find.text('view two'), findsOneWidget);
      expect(backend.viewPops, isEmpty);

      await _back(tester);
      expect(backend.viewPops, ['view_pop {route: /two}']);
    });

    testWidgets('pops the top View when no dialog is open', (tester) async {
      final backend = await _pumpPage(tester, dialogOpen: false);
      expect(find.text('view two'), findsOneWidget);

      await _back(tester);
      expect(backend.viewPops, ['view_pop {route: /two}']);
    });
  });
}
