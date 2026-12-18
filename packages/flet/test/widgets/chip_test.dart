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

/// Builds a Chip control with a `Text` leading control and [properties], and
/// returns it.
Future<Control> _pumpChip(WidgetTester tester, Map<String, dynamic> properties,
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
  return chip;
}

/// The RawChip that the Chip control built.
RawChip _rawChip(WidgetTester tester) =>
    tester.widget<RawChip>(find.byType(RawChip));

void main() {
  testWidgets('Chip without handlers looks enabled and ignores taps',
      (tester) async {
    await _pumpChip(tester, {});

    expect(_rawChip(tester).isEnabled, isTrue);
    expect(_rawChip(tester).tapEnabled, isFalse);
  });

  testWidgets('Chip without handlers has InputChip\'s leading icon color',
      (tester) async {
    await _pumpChip(tester, {});

    final context = tester.element(find.byType(Scaffold));
    final iconColor = IconTheme.of(tester.element(find.text('L'))).color;
    expect(iconColor, Theme.of(context).colorScheme.onSurfaceVariant);
  });

  testWidgets('Chip takes the leading icon color from the chip theme',
      (tester) async {
    await _pumpChip(tester, {},
        theme: ThemeData(
            chipTheme: const ChipThemeData(
                iconTheme: IconThemeData(color: Color(0xFF00FF00)))));

    final iconColor = IconTheme.of(tester.element(find.text('L'))).color;
    expect(iconColor, const Color(0xFF00FF00));
  });

  for (final event in ['on_click', 'on_select']) {
    testWidgets('Chip with $event is enabled and tappable', (tester) async {
      await _pumpChip(tester, {event: true});

      expect(_rawChip(tester).isEnabled, isTrue);
      expect(_rawChip(tester).tapEnabled, isTrue);
    });
  }

  testWidgets('Chip with on_delete is enabled and has a delete button',
      (tester) async {
    await _pumpChip(tester, {'on_delete': true});

    expect(_rawChip(tester).isEnabled, isTrue);
    expect(_rawChip(tester).onDeleted, isNotNull);
    expect(find.byIcon(Icons.clear), findsOneWidget);
  });

  testWidgets('disabled Chip is disabled', (tester) async {
    await _pumpChip(tester, {'disabled': true, 'on_click': true});

    expect(_rawChip(tester).isEnabled, isFalse);
  });

  testWidgets('selected Chip without handlers looks enabled and selected',
      (tester) async {
    await _pumpChip(tester, {'selected': true});

    expect(_rawChip(tester).isEnabled, isTrue);
    expect(_rawChip(tester).selected, isTrue);
  });

  testWidgets('adding on_delete animates the delete button in', (tester) async {
    final chip = await _pumpChip(tester, {
      'delete_drawer_animation_style': {'duration': 1000},
    });
    final before = tester.getSize(find.byType(RawChip)).width;

    chip.update({'on_delete': true}, shouldNotify: true);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 300));
    final during = tester.getSize(find.byType(RawChip)).width;
    await tester.pumpAndSettle();
    final after = tester.getSize(find.byType(RawChip)).width;

    expect(after, greaterThan(before));
    expect(during, greaterThan(before));
    expect(during, lessThan(after));
  });
}
