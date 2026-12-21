import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flet/src/widgets/error.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// Pumps a control of a type no extension knows, `FancyChart`, inside the
/// widget that [wrap] returns, on a 400 × 800 surface.
Future<void> _pumpUnknownControl(
    WidgetTester tester, Widget Function(Widget child) wrap) async {
  tester.view.devicePixelRatio = 1.0;
  tester.view.physicalSize = const Size(400, 800);
  addTearDown(tester.view.reset);

  final backend = FletBackend(
      pageUri: Uri.parse('http://localhost'),
      assetsDir: '',
      extensions: [FletCoreExtension()],
      multiView: false);
  final control = Control.fromMap({'_c': 'FancyChart', '_i': 2}, backend);

  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
    value: backend,
    child: MaterialApp(
      home: Scaffold(body: wrap(ControlWidget(control: control))),
    ),
  ));
  await tester.pumpAndSettle();
}

void main() {
  group('Unknown control error', () {
    testWidgets('fits in a Row, which leaves its width unbounded',
        (tester) async {
      await _pumpUnknownControl(tester,
          (child) => SizedBox(width: 360, child: Row(children: [child])));

      expect(tester.takeException(), isNull);
      expect(find.text('Unknown control: FancyChart'), findsOneWidget);
      expect(find.text('Learn more'), findsOneWidget);
    });

    testWidgets('fits in a short box, as tall as its content', (tester) async {
      await _pumpUnknownControl(
          tester,
          (child) => SizedBox(
              width: 360,
              height: 64,
              child: Align(alignment: Alignment.topLeft, child: child)));

      expect(tester.takeException(), isNull);
      expect(find.text('Learn more').hitTestable(), findsOneWidget);
      final box = tester.getRect(find.byType(ErrorControl));
      final link = tester.getRect(find.text('Learn more'));
      expect(box.bottom - link.bottom, 5);
    });
  });
}
