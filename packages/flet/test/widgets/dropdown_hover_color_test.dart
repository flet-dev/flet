import 'package:flet/src/controls/dropdown.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

/// A backend for building controls without a connection.
class _TestBackend extends FletBackend {
  _TestBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);
}

/// Builds a Dropdown control with [properties] and returns its field's decoration.
Future<InputDecoration> _pumpDecoration(
    WidgetTester tester, Map<String, dynamic> properties) async {
  final control = Control(
      id: 1,
      type: 'Dropdown',
      properties: {'options': [], ...properties},
      backend: _TestBackend());
  await tester.pumpWidget(
      MaterialApp(home: Scaffold(body: DropdownControl(control: control))));
  expect(tester.takeException(), isNull);
  return tester.widget<InputDecorator>(find.byType(InputDecorator)).decoration;
}

void main() {
  testWidgets('Dropdown.hover_color is the field\'s hover color',
      (tester) async {
    final decoration =
        await _pumpDecoration(tester, {'filled': true, 'hover_color': 'red'});

    expect(decoration.hoverColor, Colors.red);
  });

  testWidgets(
      'Dropdown without hover_color leaves the hover color to the theme',
      (tester) async {
    final decoration = await _pumpDecoration(tester, {'filled': true});

    // InputDecorator uses the theme's hover color when the decoration has none.
    expect(decoration.hoverColor, isNull);
  });
}
