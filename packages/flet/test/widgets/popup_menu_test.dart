import 'package:flet/src/controls/control_widget.dart';
import 'package:flet/src/flet_backend.dart';
import 'package:flet/src/flet_core_extension.dart';
import 'package:flet/src/models/control.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

class _Backend extends FletBackend {
  _Backend()
      : super(
            pageUri: Uri.parse('http://localhost'),
            assetsDir: '',
            extensions: [FletCoreExtension()],
            multiView: false);

  final events = <(int, String, dynamic)>[];

  @override
  void triggerControlEvent(Control control, String eventName, [dynamic data]) {
    events.add((control.id, eventName, data));
  }
}

/// Shows a `PopupMenuButton` with [items] and opens its menu.
Future<Control> _openMenu(WidgetTester tester, _Backend backend,
    List<Map<String, dynamic>> items) async {
  final button = Control.fromMap(
      {'_c': 'PopupMenuButton', '_i': 1, 'items': items}, backend);
  await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
    value: backend,
    child: MaterialApp(
      home: Scaffold(body: Center(child: ControlWidget(control: button))),
    ),
  ));
  await tester.tap(find.byType(PopupMenuButton<String>));
  await tester.pumpAndSettle();
  return button;
}

void main() {
  testWidgets(
      'an open popup menu shows changes to its items\' content, disabled, '
      'checked and divider state', (tester) async {
    final backend = _Backend();
    final button = Control.fromMap({
      '_c': 'PopupMenuButton',
      '_i': 1,
      'items': [
        {'_c': 'PopupMenuItem', '_i': 2, 'content': 'One', 'disabled': true},
        {'_c': 'PopupMenuItem', '_i': 3, 'content': 'Two', 'checked': false},
        {'_c': 'PopupMenuItem', '_i': 4, 'content': 'Three'},
      ],
    }, backend);
    Control item(int index) => button.children('items')[index];
    PopupMenuItem<String> menuItem(String text) =>
        tester.widget<PopupMenuItem<String>>(find.ancestor(
            of: find.text(text), matching: find.byType(PopupMenuItem<String>)));

    await tester.pumpWidget(ChangeNotifierProvider<FletBackend>.value(
      value: backend,
      child: MaterialApp(
        home: Scaffold(body: Center(child: ControlWidget(control: button))),
      ),
    ));
    await tester.tap(find.byType(PopupMenuButton<String>));
    await tester.pumpAndSettle();
    expect(menuItem('One').enabled, isFalse);
    expect(find.byIcon(Icons.done), findsNothing);

    item(0).update({'content': 'Uno', 'disabled': false}, shouldNotify: true);
    item(1).update({'checked': true}, shouldNotify: true);
    item(2).update({'content': null}, shouldNotify: true);
    await tester.pumpAndSettle();

    expect(find.text('One'), findsNothing);
    expect(menuItem('Uno').enabled, isTrue);
    expect(find.byIcon(Icons.done), findsOneWidget);
    expect(find.text('Three'), findsNothing);
    expect(find.byType(PopupMenuDivider), findsOneWidget);
  });

  for (final (from, to) in [
    (false, true),
    (null, true),
    (null, false),
    (true, null),
  ]) {
    testWidgets(
        'a focused item whose checked changes from $from to $to while the '
        'menu is open keeps the focus, so Enter selects it', (tester) async {
      final backend = _Backend();
      final button = await _openMenu(tester, backend, [
        {
          '_c': 'PopupMenuItem',
          '_i': 2,
          'content': 'One',
          if (from != null) 'checked': from,
        },
      ]);
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.pumpAndSettle();

      button.children('items')[0].update({'checked': to}, shouldNotify: true);
      await tester.pumpAndSettle();
      expect(
          find.byIcon(Icons.done), to == true ? findsOneWidget : findsNothing);
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pumpAndSettle();

      expect(find.text('One'), findsNothing);
      expect(backend.events.where((e) => e.$1 == 2 && e.$2 == 'click'),
          hasLength(1));
      expect(backend.events.where((e) => e.$1 == 1 && e.$2 == 'select'),
          hasLength(1));
    });
  }

  testWidgets(
      'Enter selects a focused item whose checked changes, not a button in '
      'its content', (tester) async {
    final backend = _Backend();
    final button = await _openMenu(tester, backend, [
      {
        '_c': 'PopupMenuItem',
        '_i': 2,
        'content': {'_c': 'TextButton', '_i': 3, 'content': 'Nested'},
        'checked': false,
      },
    ]);
    await tester.sendKeyEvent(LogicalKeyboardKey.tab);
    await tester.pumpAndSettle();

    button.children('items')[0].update({'checked': true}, shouldNotify: true);
    await tester.pumpAndSettle();
    await tester.sendKeyEvent(LogicalKeyboardKey.enter);
    await tester.pumpAndSettle();

    expect(find.text('Nested'), findsNothing);
    expect(backend.events.where((e) => e.$1 == 2 && e.$2 == 'click'),
        hasLength(1));
    expect(backend.events.where((e) => e.$1 == 1 && e.$2 == 'select'),
        hasLength(1));
    expect(backend.events.where((e) => e.$1 == 3), isEmpty);
  });

  testWidgets('a checked item doesn\'t match a lookup of a boolean key',
      (tester) async {
    await _openMenu(tester, _Backend(), [
      {
        '_c': 'PopupMenuItem',
        '_i': 2,
        'key': true,
        'content': 'One',
        'checked': true
      },
      {'_c': 'PopupMenuItem', '_i': 3, 'content': 'Two', 'checked': false},
    ]);

    expect(find.byKey(const ValueKey(true)), findsOneWidget);
    expect(find.byKey(const ValueKey(false)), findsNothing);
  });
}
