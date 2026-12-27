import 'package:flet/src/models/control.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'expressive_backend.dart';

/// Returns a `FloatingActionButtonMenu` with [count] items.
Control _menu(RecordingBackend backend, {int count = 2, bool open = false}) =>
    Control.fromMap({
      '_c': 'FloatingActionButtonMenu',
      '_i': 1,
      if (open) 'open': true,
      'items': [
        for (var i = 1; i <= count; i++)
          {
            '_c': 'FloatingActionButtonMenuItem',
            '_i': i + 1,
            'content': 'Item $i',
          }
      ],
    }, backend);

final _fab = find.byType(FloatingActionButton);

void main() {
  testWidgets('the button opens and closes the menu', (tester) async {
    final backend = RecordingBackend();
    final menu = _menu(backend);
    await pumpControl(tester, backend, menu, alignment: Alignment.bottomRight);
    expect(find.text('Item 1'), findsNothing);

    await tester.tap(_fab);
    await tester.pumpAndSettle();
    expect(find.text('Item 1'), findsOneWidget);
    expect(menu.get('open'), isTrue);

    await tester.tap(_fab);
    await tester.pumpAndSettle();
    expect(find.text('Item 1'), findsNothing);
    expect(backend.events, [(1, 'change', true), (1, 'change', false)]);
  });

  testWidgets('an item reports a click and closes the menu', (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _menu(backend, open: true),
        alignment: Alignment.bottomRight);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Item 2'));
    await tester.pumpAndSettle();
    expect(find.text('Item 2'), findsNothing);
    expect(backend.events, [(1, 'change', false), (3, 'click', null)]);
  });

  for (final (name, close) in [
    ('a tap outside', (WidgetTester t) => t.tapAt(const Offset(400, 20))),
    ('Escape', (WidgetTester t) => t.sendKeyEvent(LogicalKeyboardKey.escape)),
    (
      'going back',
      (WidgetTester t) =>
          t.state<NavigatorState>(find.byType(Navigator)).maybePop()
    ),
  ]) {
    testWidgets('$name closes the menu', (tester) async {
      final backend = RecordingBackend();
      await pumpControl(tester, backend, _menu(backend),
          alignment: Alignment.bottomRight);
      await tester.sendKeyEvent(LogicalKeyboardKey.tab);
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pumpAndSettle();
      expect(find.text('Item 1'), findsOneWidget);
      await close(tester);
      await tester.pumpAndSettle();
      expect(find.text('Item 1'), findsNothing);
      expect(_fab, findsOneWidget);
      expect(backend.events.last, (1, 'change', false));
    });
  }

  for (final textDirection in TextDirection.values) {
    for (final alignment in [
      Alignment.topLeft,
      Alignment.topRight,
      Alignment.bottomLeft,
      Alignment.bottomRight,
      Alignment.bottomCenter,
    ]) {
      testWidgets(
          'the menu opens inside the window from $alignment in '
          '${textDirection.name}', (tester) async {
        final backend = RecordingBackend();
        await pumpControl(tester, backend, _menu(backend, count: 6, open: true),
            alignment: alignment, textDirection: textDirection);
        await tester.pumpAndSettle();
        final fab = tester.getRect(_fab);
        const window = Rect.fromLTWH(0, 0, 800, 600);
        for (var i = 1; i <= 6; i++) {
          final item =
              tester.getRect(find.widgetWithText(FilledButton, 'Item $i'));
          expect(window.expandToInclude(item), window);
          expect(item.overlaps(fab), isFalse);
          if (alignment.x != 0) {
            expect(alignment.x > 0 ? item.right : item.left,
                alignment.x > 0 ? fab.right : fab.left);
          }
        }
      });
    }
  }

  testWidgets('Python can close the menu, and removing it is safe',
      (tester) async {
    final backend = RecordingBackend();
    final menu = _menu(backend, open: true);
    await pumpControl(tester, backend, menu, alignment: Alignment.bottomRight);
    await tester.pumpAndSettle();
    menu.update({'open': false}, shouldNotify: true);
    await tester.pumpAndSettle();
    expect(find.text('Item 1'), findsNothing);
    expect(backend.events, isEmpty);

    menu.update({'open': true}, shouldNotify: true);
    await tester.pumpAndSettle();
    await tester.pumpWidget(const MaterialApp(home: SizedBox()));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });

  testWidgets('screen readers find a labeled button', (tester) async {
    final handle = tester.ensureSemantics();
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _menu(backend));
    expect(
        tester.getSemantics(find.bySemanticsLabel('Show menu')),
        isSemantics(
            isButton: true,
            hasTapAction: true,
            hasExpandedState: true,
            isExpanded: false));
    handle.dispose();
  });

  testWidgets('removing an open menu reports nothing', (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _menu(backend, open: true));
    await tester.pumpAndSettle();
    await pumpControl(
        tester,
        backend,
        Control.fromMap(
            {'_c': 'Container', '_i': 9, 'width': 10, 'height': 10}, backend));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(find.text('Item 1'), findsNothing);
    expect(backend.events, isEmpty);
  });

  testWidgets('Escape closes a menu Python opened, and focus goes back',
      (tester) async {
    final backend = RecordingBackend();
    final column = Control.fromMap({
      '_c': 'Column',
      '_i': 20,
      'controls': [
        {'_c': 'TextField', '_i': 21, 'autofocus': true},
        {
          '_c': 'FloatingActionButtonMenu',
          '_i': 1,
          'items': [
            {'_c': 'FloatingActionButtonMenuItem', '_i': 2, 'content': 'Item 1'}
          ]
        },
      ]
    }, backend);
    await pumpControl(tester, backend, column);
    await tester.pumpAndSettle();
    final focused = FocusManager.instance.primaryFocus;
    expect(find.byType(EditableText), findsOneWidget);

    column.children('controls')[1].update({'open': true}, shouldNotify: true);
    await tester.pumpAndSettle();
    expect(find.text('Item 1'), findsOneWidget);
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pumpAndSettle();
    expect(find.text('Item 1'), findsNothing);
    expect(FocusManager.instance.primaryFocus, focused);
  });

  testWidgets('a long menu scrolls inside the window after it shrinks',
      (tester) async {
    addTearDown(tester.view.reset);
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(800, 1000);
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _menu(backend, count: 6, open: true),
        alignment: Alignment.bottomRight);
    await tester.pumpAndSettle();
    tester.view.physicalSize = const Size(800, 300);
    await tester.pumpAndSettle();
    final viewport = find.byType(SingleChildScrollView);
    expect(tester.getRect(viewport).top, greaterThanOrEqualTo(0));
    expect(viewport, paints..clipRect());
    await tester.ensureVisible(find.text('Item 1'));
    await tester.pumpAndSettle();
    expect(tester.getRect(find.text('Item 1')).top, greaterThan(0));
  });
}
