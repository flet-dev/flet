import 'package:flet/src/models/control.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'expressive_backend.dart';

/// Shows a `ButtonGroup` of the buttons A, B and C with the ids 2, 3 and 4.
Future<Control> _pumpGroup(WidgetTester tester, RecordingBackend backend,
    [Map<String, dynamic> props = const {}]) async {
  final group = Control.fromMap({
    '_c': 'ButtonGroup',
    '_i': 1,
    'items': [
      for (final (i, name) in ['A', 'B', 'C'].indexed)
        {
          '_c': 'ButtonGroupItem',
          '_i': i + 2,
          'content': 'Button $name',
          'value': name,
          if (name == 'C') 'disabled': props['disabled_c'] ?? false,
        }
    ],
    ...props,
  }, backend);
  await pumpControl(tester, backend, group);
  return group;
}

Finder _button(String name) =>
    find.widgetWithText(FilledButton, 'Button $name');

/// The shape of the button [name] once animations end.
RoundedRectangleBorder _shape(WidgetTester tester, String name) => tester
    .widget<Material>(find
        .descendant(of: _button(name), matching: find.byType(Material))
        .first)
    .shape! as RoundedRectangleBorder;

void main() {
  group('Pressing a button of a standard group', () {
    testWidgets('widens it and narrows its neighbors by the same amount',
        (tester) async {
      await _pumpGroup(tester, RecordingBackend());
      final widths = [
        for (final n in ['A', 'B', 'C']) tester.getSize(_button(n)).width
      ];
      final groupWidth = tester.getSize(find.byType(Row).first).width;

      final gesture = await tester.startGesture(tester.getCenter(_button('B')));
      await tester.pump(kPressTimeout);
      await tester.pumpAndSettle();

      expect(tester.getSize(_button('B')).width,
          moreOrLessEquals(widths[1] * 1.15, epsilon: 0.1));
      expect(tester.getSize(_button('A')).width, lessThan(widths[0]));
      expect(tester.getSize(_button('C')).width, lessThan(widths[2]));
      expect(tester.getSize(find.byType(Row).first).width,
          moreOrLessEquals(groupWidth, epsilon: 0.1));

      await gesture.up();
      await tester.pumpAndSettle();
      expect(tester.getSize(_button('B')).width,
          moreOrLessEquals(widths[1], epsilon: 0.1));
    });

    testWidgets('keeps the widths when animations are off', (tester) async {
      final backend = RecordingBackend();
      final group = await _pumpGroup(tester, backend);
      await pumpControl(tester, backend, group, disableAnimations: true);
      final width = tester.getSize(_button('B')).width;
      final gesture = await tester.startGesture(tester.getCenter(_button('B')));
      await tester.pump(kPressTimeout);
      await tester.pumpAndSettle();
      expect(tester.getSize(_button('B')).width, width);
      await gesture.up();
      await tester.pumpAndSettle();
    });

    testWidgets('keeps the width of the group while two buttons are pressed',
        (tester) async {
      await _pumpGroup(tester, RecordingBackend());
      final groupWidth = tester.getSize(find.byType(Row).first).width;
      final gestures = [
        for (final n in ['A', 'C'])
          await tester.startGesture(tester.getCenter(_button(n)))
      ];
      await tester.pump(kPressTimeout);
      await tester.pumpAndSettle();
      expect(tester.getSize(find.byType(Row).first).width,
          moreOrLessEquals(groupWidth, epsilon: 0.1));
      for (final gesture in gestures) {
        await gesture.up();
      }
      await tester.pumpAndSettle();
    });

    testWidgets('ends when the group becomes connected', (tester) async {
      final group = await _pumpGroup(tester, RecordingBackend());
      final width = tester.getSize(_button('B')).width;
      final gesture = await tester.startGesture(tester.getCenter(_button('B')));
      await tester.pump(kPressTimeout);
      await tester.pumpAndSettle();
      group.update({'connected': true}, shouldNotify: true);
      await tester.pumpAndSettle();
      expect(tester.getSize(_button('B')).width,
          moreOrLessEquals(width, epsilon: 0.1));
      await gesture.up();
      await tester.pumpAndSettle();
    });

    testWidgets('ends when animations are turned off meanwhile',
        (tester) async {
      final backend = RecordingBackend();
      final group = await _pumpGroup(tester, backend);
      final width = tester.getSize(_button('B')).width;
      final gesture = await tester.startGesture(tester.getCenter(_button('B')));
      await tester.pump(kPressTimeout);
      await tester.pumpAndSettle();
      await pumpControl(tester, backend, group, disableAnimations: true);
      await gesture.up();
      await tester.pumpAndSettle();
      expect(tester.getSize(_button('B')).width,
          moreOrLessEquals(width, epsilon: 0.1));
    });

    testWidgets('is safe when the pressed button leaves the group',
        (tester) async {
      final group = await _pumpGroup(tester, RecordingBackend());
      final gesture = await tester.startGesture(tester.getCenter(_button('B')));
      await tester.pump(kPressTimeout);
      await tester.pump(const Duration(milliseconds: 50));
      group.children('items')[1].update({'visible': false}, shouldNotify: true);
      await tester.pumpAndSettle();
      expect(find.text('Button B'), findsNothing);
      await gesture.up();
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });
  });

  group('Clicking a button', () {
    testWidgets('only reports the click in a group that is not selectable',
        (tester) async {
      final backend = RecordingBackend();
      await _pumpGroup(tester, backend);
      await tester.tap(_button('B'));
      expect(backend.events, [(3, 'click', null)]);
    });

    testWidgets('moves a single selection and keeps the last one',
        (tester) async {
      final backend = RecordingBackend();
      final group = await _pumpGroup(tester, backend, {
        'selectable': true,
        'selected': ['A']
      });
      await tester.tap(_button('B'));
      await tester.pumpAndSettle();
      expect(group.get('selected'), ['B']);
      expect(tester.widget<FilledButton>(_button('A')).isSelected, isFalse);
      expect(tester.widget<FilledButton>(_button('B')).isSelected, isTrue);

      await tester.tap(_button('B'));
      expect(group.get('selected'), ['B']);
      expect(backend.events.where((e) => e.$2 == 'change').map((e) => e.$3), [
        ['B']
      ]);
    });

    testWidgets('adds to and empties a multiple selection when allowed',
        (tester) async {
      final group = await _pumpGroup(tester, RecordingBackend(), {
        'selectable': true,
        'allow_multiple_selection': true,
        'allow_empty_selection': true,
        'selected': ['A']
      });
      await tester.tap(_button('B'));
      expect(group.get('selected'), ['A', 'B']);
      await tester.tap(_button('A'));
      await tester.tap(_button('B'));
      expect(group.get('selected'), isEmpty);
      await tester.pumpAndSettle();
    });

    testWidgets('does nothing when the button is disabled', (tester) async {
      final backend = RecordingBackend();
      await _pumpGroup(tester, backend, {'disabled_c': true});
      await tester.tap(_button('C'));
      expect(backend.events, isEmpty);
    });
  });

  testWidgets(
      'a connected group rounds its ends and its selected button, and '
      'touching buttons have small corners', (tester) async {
    await _pumpGroup(tester, RecordingBackend(), {
      'connected': true,
      'selectable': true,
      'selected': ['B']
    });
    await tester.pumpAndSettle();
    expect(
        _shape(tester, 'A').borderRadius,
        const BorderRadiusDirectional.horizontal(
            start: Radius.circular(20), end: Radius.circular(8)));
    expect(_shape(tester, 'B').borderRadius, BorderRadius.circular(20));
    expect(
        _shape(tester, 'C').borderRadius,
        const BorderRadiusDirectional.horizontal(
            start: Radius.circular(8), end: Radius.circular(20)));
    expect(
        tester.getTopLeft(_button('B')).dx -
            tester.getTopRight(_button('A')).dx,
        2);
  });
}
