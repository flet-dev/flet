import 'package:flet/src/models/control.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'expressive_backend.dart';

/// Returns a `FloatingToolbar` with an icon button and a main action.
Control _toolbar(RecordingBackend backend,
        [Map<String, dynamic> props = const {}]) =>
    Control.fromMap({
      '_c': 'FloatingToolbar',
      '_i': 1,
      'controls': [
        {
          '_c': 'IconButton',
          '_i': 2,
          'icon': {'_c': 'Text', '_i': 3, 'value': 'Bold'}
        },
      ],
      'floating_action_button': {
        '_c': 'FloatingActionButton',
        '_i': 4,
        'content': 'Add'
      },
      ...props,
    }, backend);

void main() {
  testWidgets('a collapsed toolbar leaves only its main action, and expands',
      (tester) async {
    final backend = RecordingBackend();
    final toolbar = _toolbar(backend, {'expanded': false});
    await pumpControl(tester, backend, toolbar);
    expect(find.text('Bold').hitTestable(), findsNothing);
    expect(tester.getSize(find.byType(Flex).first).width, 56);
    await tester.tap(find.text('Add'));
    expect(backend.events, [(4, 'click', null)]);

    toolbar.update({'expanded': true}, shouldNotify: true);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bold'));
    expect(backend.events.last, (2, 'click', null));
  });

  testWidgets('a vertical toolbar puts its main action below', (tester) async {
    final backend = RecordingBackend();
    await pumpControl(
        tester, backend, _toolbar(backend, {'direction': 'vertical'}));
    expect(tester.getTopLeft(find.byType(FloatingActionButton)).dy,
        greaterThan(tester.getBottomLeft(find.text('Bold')).dy));
  });

  testWidgets('a vibrant toolbar recolors only standard icon buttons',
      (tester) async {
    final backend = RecordingBackend();
    Map<String, dynamic> button(int id, String type) => {
          '_c': type,
          '_i': id,
          'icon': {'_c': 'Icon', '_i': id + 10, 'icon': 0}
        };
    await pumpControl(
        tester,
        backend,
        _toolbar(backend, {
          'vibrant': true,
          'controls': [
            button(5, 'IconButton'),
            button(6, 'FilledIconButton'),
          ],
        }));
    final colors = Theme.of(tester.element(find.byType(Scaffold))).colorScheme;
    Color? iconColor(int index) =>
        IconTheme.of(tester.element(find.byType(Icon).at(index))).color;
    expect(iconColor(0), colors.onPrimaryContainer);
    expect(iconColor(1), colors.onPrimary);
  });
}
