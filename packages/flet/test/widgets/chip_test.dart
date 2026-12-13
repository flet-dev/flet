import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

/// A backend for building controls without a connection.
class _TestBackend extends FletBackend {
  _TestBackend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [],
            multiView: false);
}

/// Builds a Chip control with a `Text` leading control and [properties].
Future<void> _pumpChip(WidgetTester tester, Map<String, dynamic> properties,
    {ThemeData? theme}) async {
  final backend = _TestBackend();
  final chip = Control.fromMap({
    '_c': 'Chip',
    '_i': 1,
    'label': 'Explore topics',
    'leading': {'_c': 'Text', '_i': 2, 'value': 'L'},
    ...properties,
  }, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
    value: backend,
    child: MaterialApp(
      theme: theme,
      home: Scaffold(body: Center(child: ControlWidget(control: chip))),
    ),
  ));
  expect(tester.takeException(), isNull);
}

/// The RawChip that the Chip control built.
RawChip _rawChip(WidgetTester tester) =>
    tester.widget<RawChip>(find.byType(RawChip));

void main() {
  testWidgets('Chip without handlers is display-only and looks enabled',
      (tester) async {
    await _pumpChip(tester, {});

    expect(find.byType(InputChip), findsNothing);
    expect(find.byType(Chip), findsOneWidget);
    expect(_rawChip(tester).isEnabled, isTrue);
    expect(_rawChip(tester).tapEnabled, isFalse);
  });

  testWidgets('display-only Chip keeps InputChip\'s leading icon color',
      (tester) async {
    await _pumpChip(tester, {});

    final context = tester.element(find.byType(Scaffold));
    final iconColor = IconTheme.of(tester.element(find.text('L'))).color;
    expect(iconColor, Theme.of(context).colorScheme.onSurfaceVariant);
  });

  testWidgets('display-only Chip takes the leading icon color from the theme',
      (tester) async {
    await _pumpChip(tester, {},
        theme: ThemeData(
            chipTheme: const ChipThemeData(
                iconTheme: IconThemeData(color: Color(0xFF00FF00)))));

    final iconColor = IconTheme.of(tester.element(find.text('L'))).color;
    expect(iconColor, const Color(0xFF00FF00));
  });

  for (final event in ['on_click', 'on_select', 'on_delete']) {
    testWidgets('Chip with $event is an enabled InputChip', (tester) async {
      await _pumpChip(tester, {event: true});

      expect(find.byType(InputChip), findsOneWidget);
      expect(_rawChip(tester).isEnabled, isTrue);
    });
  }

  testWidgets('disabled Chip is a disabled InputChip', (tester) async {
    await _pumpChip(tester, {'disabled': true, 'on_click': true});

    expect(find.byType(InputChip), findsOneWidget);
    expect(_rawChip(tester).isEnabled, isFalse);
  });

  testWidgets('selected Chip without handlers stays an InputChip',
      (tester) async {
    await _pumpChip(tester, {'selected': true});

    expect(find.byType(InputChip), findsOneWidget);
    expect(_rawChip(tester).selected, isTrue);
  });
}
