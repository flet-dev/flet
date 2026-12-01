import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/controls/dropdown.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/models/control.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

class _TestBackend extends FletBackend {
  _TestBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);
}

void main() {
  for (final wrap in [false, true]) {
    testWidgets('Dropdown width in a stretch-aligned Column with wrap=$wrap',
        (tester) async {
      final backend = _TestBackend();
      final column = Control.fromMap({
        '_c': 'Column',
        '_i': 1,
        'wrap': wrap,
        'horizontal_alignment': 'stretch',
        'controls': [
          {'_c': 'Dropdown', '_i': 2, 'options': []},
        ],
      }, backend);
      await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
        value: backend,
        child: MaterialApp(
          home: Scaffold(
            body: SizedBox(width: 400, child: ControlWidget(control: column)),
          ),
        ),
      ));

      expect(tester.takeException(), isNull);
      final fieldWidth = tester.getSize(find.byType(TextField)).width;
      expect(fieldWidth, wrap ? lessThan(400) : equals(400));
    });
  }

  testWidgets('Dropdown.expanded_insets is applied when expand is set',
      (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'expand': 1,
          'expanded_insets': {
            'left': 40.0,
            'top': 0.0,
            'right': 40.0,
            'bottom': 0.0
          },
          'options': [],
        },
        backend: backend);

    await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: DropdownControl(control: control))));

    expect(tester.takeException(), isNull);
    final menu =
        tester.widget<DropdownMenu<String>>(find.byType(DropdownMenu<String>));
    expect(menu.expandedInsets, const EdgeInsets.fromLTRB(40, 0, 40, 0));
  });

  testWidgets(
      'Dropdown falls back to zero insets when expand is set without expanded_insets',
      (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'expand': 1,
          'options': [],
        },
        backend: backend);

    await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: DropdownControl(control: control))));

    expect(tester.takeException(), isNull);
    final menu =
        tester.widget<DropdownMenu<String>>(find.byType(DropdownMenu<String>));
    expect(menu.expandedInsets, EdgeInsets.zero);
  });

  testWidgets('Dropdown has null expandedInsets when not expanded',
      (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'expanded_insets': {
            'left': 40.0,
            'top': 0.0,
            'right': 40.0,
            'bottom': 0.0
          },
          'options': [],
        },
        backend: backend);

    await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: DropdownControl(control: control))));

    expect(tester.takeException(), isNull);
    final menu =
        tester.widget<DropdownMenu<String>>(find.byType(DropdownMenu<String>));
    expect(menu.expandedInsets, isNull);
  });

  testWidgets(
      'Dropdown.text_input_action NEXT moves focus from an editable '
      'dropdown', (tester) async {
    final backend = _TestBackend();
    final control = Control(
        id: 1,
        type: 'Dropdown',
        properties: {
          'editable': true,
          'text_input_action': 'next',
          'options': [],
        },
        backend: backend);
    final next = FocusNode();
    addTearDown(next.dispose);
    await tester.pumpWidget(MaterialApp(
        home: Scaffold(
            body: Column(children: [
      DropdownControl(control: control),
      TextField(focusNode: next),
    ]))));

    expect(
        tester
            .widget<TextField>(find.descendant(
                of: find.byType(DropdownMenu<String>),
                matching: find.byType(TextField)))
            .textInputAction,
        TextInputAction.next);

    await tester.tap(find.byType(DropdownMenu<String>));
    await tester.pumpAndSettle();
    await tester.testTextInput.receiveAction(TextInputAction.next);
    await tester.pumpAndSettle();
    expect(next.hasFocus, isTrue);
  });
}
