import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'expressive_backend.dart';

/// Returns a `SplitButton` with the menu [items].
Control _splitButton(RecordingBackend backend,
        {List<String> items = const ['Schedule'], bool disabled = false}) =>
    Control.fromMap({
      '_c': 'SplitButton',
      '_i': 1,
      'content': 'Send',
      'disabled': disabled,
      'items': [
        for (final (i, item) in items.indexed)
          {'_c': 'PopupMenuItem', '_i': i + 2, 'content': item}
      ],
    }, backend);

final _arrow = find.byIcon(Icons.keyboard_arrow_down);

void main() {
  testWidgets('the main button reports a click and opens no menu',
      (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _splitButton(backend));
    await tester.tap(find.text('Send'));
    await tester.pumpAndSettle();
    expect(backend.events, [(1, 'click', null)]);
    expect(find.text('Schedule'), findsNothing);
  });

  testWidgets('the arrow opens the menu below, and an item closes it',
      (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _splitButton(backend));
    await tester.tap(_arrow);
    await tester.pumpAndSettle();
    expect(tester.getTopLeft(find.text('Schedule')).dy,
        greaterThan(tester.getBottomLeft(find.text('Send')).dy));
    await tester.tap(find.text('Schedule'));
    await tester.pumpAndSettle();
    expect(find.text('Schedule'), findsNothing);
    expect(backend.events.map((e) => (e.$1, e.$2)).toSet(),
        {(1, 'open'), (2, 'click'), (1, 'close')});
  });

  testWidgets('dismissing the menu reports that it closed', (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _splitButton(backend));
    await tester.tap(_arrow);
    await tester.pumpAndSettle();
    await tester.tapAt(const Offset(5, 5));
    await tester.pumpAndSettle();
    expect(backend.events, [(1, 'open', null), (1, 'close', null)]);
  });

  testWidgets('the menu button is disabled without items', (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _splitButton(backend, items: []));
    await tester.tap(_arrow);
    await tester.pumpAndSettle();
    expect(backend.events, isEmpty);
  });

  testWidgets('both parts ignore clicks when the control is disabled',
      (tester) async {
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _splitButton(backend, disabled: true));
    await tester.tap(find.text('Send'));
    await tester.tap(_arrow);
    await tester.pumpAndSettle();
    expect(backend.events, isEmpty);
  });

  testWidgets('a long label shrinks instead of overflowing', (tester) async {
    final backend = RecordingBackend();
    final button = _splitButton(backend)
      ..update({'content': 'A very long label ' * 10});
    await pumpControl(tester, backend, button);
    expect(tester.takeException(), isNull);
  });

  testWidgets('screen readers find a labeled menu button', (tester) async {
    final handle = tester.ensureSemantics();
    final backend = RecordingBackend();
    await pumpControl(tester, backend, _splitButton(backend));
    expect(
        tester.getSemantics(find.bySemanticsLabel('Show menu')),
        isSemantics(
            isButton: true,
            hasTapAction: true,
            hasExpandedState: true,
            isExpanded: false));
    expect(tester.getSemantics(find.bySemanticsLabel('Send')),
        isSemantics(isButton: true, hasTapAction: true));
    handle.dispose();
  });
}
